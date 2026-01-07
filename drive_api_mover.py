import time
from typing import Optional, Dict, Any
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.oauth2.service_account import Credentials
import config
import re


class DriveAPIMover:

    def __init__(self, credentials: Credentials):
        self.credentials = credentials
        self.service = build('drive', 'v3', credentials=credentials)
        config.logger.info("✓ Đã khởi tạo Drive API service")

    def create_shared_drive(self, name: str, request_id: Optional[str] = None) -> Dict[str, Any]:
        if not request_id:
            request_id = f"create_sd_{int(time.time() * 1000)}"

        try:
            drive_metadata = {'name': name}
            drive = self.service.drives().create(
                body=drive_metadata,
                requestId=request_id,
                fields='id, name'
            ).execute()

            drive_id = drive.get('id')
            config.logger.info(f"✅ Đã tạo Shared Drive!")
            config.logger.info(f"   • ID: {drive_id}")
            config.logger.info(f"   • Name: {drive.get('name')}")

            return drive

        except HttpError as e:
            config.logger.error(f"❌ Lỗi tạo Shared Drive: {e}")
            raise

    def move_to_shared_drive(
            self,
            file_id: str,
            source_parent_id: Optional[str],
            destination_drive_id: str,
            max_retries: int = 5) -> bool:
        """
        Move file/folder vào Shared Drive với retry logic (5 lần)
        """
        for attempt in range(max_retries):
            try:
                # Lấy thông tin
                file_info = self.service.files().get(
                    fileId=file_id,
                    fields='id, name, mimeType, parents, driveId',
                    supportsAllDrives=True
                ).execute()

                file_name = file_info.get('name')
                current_parents = file_info.get('parents', [])
                current_drive_id = file_info.get('driveId')

                if attempt == 0:
                    config.logger.info(f"      → Move: {file_name}")

                if current_drive_id and not current_parents:
                    config.logger.warning(f"      ⚠️ Đây là Shared Drive root, không thể move")
                    config.logger.warning(f"         Drive ID: {current_drive_id}")
                    return False

                # Kiểm tra trường hợp không có parent (My Drive root)
                if not current_parents and not current_drive_id:
                    config.logger.warning(f"      ⚠️ File không có parent (có thể là My Drive root)")
                    return False

                # Move
                previous_parents = ','.join(current_parents)

                self.service.files().update(
                    fileId=file_id,
                    addParents=destination_drive_id,
                    removeParents=previous_parents,
                    supportsAllDrives=True,
                    fields='id'
                ).execute()

                config.logger.info(f"      ✅ OK")
                return True

            except Exception as e:
                error_msg = str(e)[:80]

                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    config.logger.warning(f"      ⚠️ Retry {attempt + 1}/{max_retries}: {error_msg}")
                    config.logger.warning(f"         Wait {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    config.logger.error(f"      ❌ FAILED after {max_retries} tries")
                    config.logger.error(f"         Error: {error_msg}")
                    return False

        return False

    def copy_entire_shared_drive_contents(
            self,
            source_drive_id: str,
            destination_drive_id: str,
            max_items: int = 500000
    ) -> tuple[int, int, int]:
        """
        Move TẤT CẢ items (files + folders) từ SD nguồn sang SD đích
        Hỗ trợ retry và tracking failed items
        """
        config.logger.info(f"Moving ALL items from SD...")

        moved_count = 0
        failed_items = []

        try:
            # Lấy TẤT CẢ items ở root level
            page_token = None
            all_root_items = []

            while True:
                response = self.service.files().list(
                    q=f"'{source_drive_id}' in parents and trashed=false",
                    spaces='drive',
                    corpora='drive',
                    driveId=source_drive_id,
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                    fields='nextPageToken, files(id, name, mimeType)',
                    pageSize=100,
                    pageToken=page_token
                ).execute()

                files = response.get('files', [])
                all_root_items.extend(files)

                page_token = response.get('nextPageToken')
                if not page_token:
                    break

            total_items = len(all_root_items)
            config.logger.info(f"    Found {len(all_root_items)} items at root")

            # Move TỪNG item
            for idx, item in enumerate(all_root_items, 1):
                if moved_count >= max_items:
                    config.logger.warning(f"    ⚠️ Reached limit {max_items}")
                    break

                file_id = item.get('id')
                file_name = item.get('name')
                mime_type = item.get('mimeType')

                item_type = 'Folder' if mime_type == 'application/vnd.google-apps.folder' else 'File'
                config.logger.info(f"    [{idx}/{len(all_root_items)}] {file_name} ({item_type})")

                # Move với retry
                success = self.move_to_shared_drive(
                    file_id=file_id,
                    source_parent_id=source_drive_id,
                    destination_drive_id=destination_drive_id,
                    max_retries=5
                )

                if success:
                    moved_count += 1
                else:
                    failed_items.append({
                        'name': file_name,
                        'type': item_type,
                        'id': file_id
                    })

                # Rate limiting
                time.sleep(0.3)

            # Summary
            failed_count = len(failed_items)
            config.logger.info(f"\n    ✅ Moved: {moved_count}/{len(all_root_items)}")

            if failed_items:
                config.logger.error(f"    ❌ Failed: {len(failed_items)} items")
                for item in failed_items[:5]:
                    config.logger.error(f"       • {item['name']} ({item['type']})")
                if len(failed_items) > 5:
                    config.logger.error(f"       ... and {len(failed_items) - 5} more")

            return moved_count, total_items, failed_count

        except HttpError as e:
            config.logger.error(f"❌ Error copying SD: {e}")
            return moved_count, 0, 0

    def get_file_info(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Lấy thông tin file/folder"""
        try:
            file_info = self.service.files().get(
                fileId=file_id,
                fields='id, name, mimeType, parents, driveId',
                supportsAllDrives=True
            ).execute()
            return file_info
        except HttpError as e:
            config.logger.error(f"❌ Error getting file info: {e}")
            return None

    def is_shared_drive(self, file_id: str) -> bool:
        """Kiểm tra xem ID có phải là Shared Drive root không"""
        try:
            drive_info = self.service.drives().get(
                driveId=file_id,
                fields='id, name'
            ).execute()

            if drive_info and drive_info.get('id'):
                config.logger.info(f"    → Shared Drive: '{drive_info.get('name')}'")
                return True

            return False

        except HttpError:
            return False

    def list_shared_drives(self, page_size: int = 100):
        drives = []
        page_token = None

        while True:
            params = {"pageSize": page_size}
            if page_token:
                params["pageToken"] = page_token

            response = self.service.drives().list(**params).execute()
            drives.extend(response.get('drives', []))

            page_token = response.get('nextPageToken')
            if not page_token:
                break

        return drives

    def get_next_sd_index(self, prefix: str, pad: int = 2) -> int:
        drives = self.list_shared_drives()
        max_index = 0

        escaped_prefix = re.escape(prefix)
        pattern = re.compile(rf"^{escaped_prefix}0*?(\d+)$")

        for drive in drives:
            name = drive.get("name", "")
            m = pattern.match(name)
            if m:
                try:
                    index = int(m.group(1))
                    if index > max_index:
                        max_index = index
                except ValueError:
                    continue

        return max_index + 1

    def format_sd_name_with_index(self, prefix: str, index: int, pad: int = 2) -> str:
        return f"{prefix}{str(index).zfill(pad)}"
