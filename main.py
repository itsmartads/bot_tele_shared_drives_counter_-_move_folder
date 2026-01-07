# import asyncio
# import requests
# import time
# import config
# from typing import List, Dict, Any
# from gspread import Cell, Worksheet
# from sheet_handler import SheetHandler
# from drive_api_mover import DriveAPIMover
#
#
# # ============================================================================
# # BƯỚC 1: TRIGGER GAS VÀ CHỜ ĐẾM XONG
# # ============================================================================
#
# async def step_1_trigger_gas_counting(sheet_handler: SheetHandler, worksheet: Worksheet) -> bool:
#     """
#     ⭐ FIXED: Heartbeat detection với retry 5 lần khi GAS crash
#     """
#     config.logger.info("=" * 80)
#     config.logger.info("BƯỚC 1: Kích hoạt GAS TRIGGER để đếm files (30p limit)")
#     config.logger.info("=" * 80)
#
#     # Kiểm tra progress ban đầu
#     config.logger.info("\n📊 Kiểm tra progress hiện tại...")
#     initial_progress = await check_counting_progress(worksheet)
#     config.logger.info(f"   • Tổng Done rows: {initial_progress['total']}")
#     config.logger.info(f"   • Đã có Amount: {initial_progress['completed']}")
#     config.logger.info(f"   • Còn thiếu: {initial_progress['remaining']}")
#
#     if initial_progress['remaining'] == 0 and initial_progress['total'] > 0:
#         config.logger.info("\n✅ ĐÃ HOÀN THÀNH 100%!")
#         worksheet.update_cell(config.FLAG_ROW, config.FLAG_COL, "")
#         return True
#
#     if initial_progress['completed'] > 0:
#         config.logger.info(f"\n📌 Đã có {initial_progress['completed']} rows được đếm trước đó")
#         config.logger.info(f"   → Sẽ tiếp tục đếm {initial_progress['remaining']} rows còn lại")
#
#     # Gọi GAS để tạo trigger
#     config.logger.info("\n🚀 Gọi GAS để tạo trigger...")
#     try:
#         response = requests.get(f"{config.GAS_WEBAPP_URL}?action=start", timeout=30)
#
#         if response.status_code != 200:
#             config.logger.error(f"❌ HTTP Error: Status {response.status_code}")
#             return False
#
#         try:
#             result = response.json()
#             if result.get('status') != 'success':
#                 config.logger.error(f"❌ GAS trả về lỗi: {result.get('message', 'Unknown error')}")
#                 return False
#
#             config.logger.info(f"✓ {result.get('message', 'Trigger created')}")
#
#         except ValueError as json_err:
#             config.logger.error(f"❌ Lỗi parse JSON: {json_err}")
#             config.logger.error(f"   Response body: {response.text[:200]}")
#             return False
#
#     except requests.exceptions.Timeout:
#         config.logger.error(f"❌ Timeout khi gọi GAS (>30s)")
#         return False
#     except requests.exceptions.RequestException as e:
#         config.logger.error(f"❌ Lỗi khi gọi GAS: {e}")
#         return False
#
#     # ⭐⭐⭐ HEARTBEAT DETECTION (FIXED) ⭐⭐⭐
#     config.logger.info("\n⏳ Bắt đầu polling flag với HEARTBEAT detection...")
#     max_wait_time = 7200  # 2 giờ
#     start_time = time.time()
#     check_interval = 30  # 30 giây
#     last_log_time = start_time
#     last_progress = initial_progress
#
#     # ⭐ Heartbeat tracking (FIXED: dùng thời gian tương đối)
#     heartbeat_timeout = 35 * 60  # 35 phút không thấy flag update → GAS chết (GAS limit = 30 phút)
#     last_flag_value = None
#     last_flag_seen_time = None
#
#     while time.time() - start_time < max_wait_time:
#         await asyncio.sleep(check_interval)
#         elapsed = time.time() - start_time
#
#         try:
#             flag_value = worksheet.cell(config.FLAG_ROW, config.FLAG_COL).value
#         except Exception as e:
#             config.logger.warning(f"⚠️ Lỗi đọc flag: {e}")
#             continue
#
#         # ⭐⭐⭐ PARSE FLAG STATUS (CRITICAL FIX) ⭐⭐⭐
#         flag_status = str(flag_value).strip() if flag_value else ""
#
#         # Chỉ parse nếu có format "STATUS_timestamp" (timestamp phải là số)
#         if flag_value and "_" in str(flag_value):
#             try:
#                 parts = str(flag_value).split("_", 1)
#                 # Kiểm tra phần sau _ có phải timestamp không
#                 if len(parts) > 1 and parts[1].isdigit():
#                     # Format: RUNNING_1732435200 → flag_status = "RUNNING"
#                     flag_status = parts[0]
#                 # Nếu không phải timestamp → giữ nguyên flag_value
#                 # Format: COUNT_DONE → flag_status = "COUNT_DONE" (đã gán ở trên)
#             except (ValueError, IndexError):
#                 pass
#
#         # ⭐⭐⭐ TRACK HEARTBEAT (FIXED: dùng Python time thay vì GAS timestamp) ⭐⭐⭐
#         if flag_value != last_flag_value:
#             # Flag đã thay đổi → GAS còn sống!
#             last_flag_value = flag_value
#             last_flag_seen_time = time.time()
#             config.logger.debug(f"💓 Heartbeat: Flag updated to '{flag_value}'")
#
#         # ⭐⭐⭐ DETECT GAS CRASH (CRITICAL FIX) ⭐⭐⭐
#         if last_flag_seen_time and flag_status == "RUNNING":
#             silence_duration = time.time() - last_flag_seen_time
#
#             if silence_duration > heartbeat_timeout:
#                 config.logger.error(f"\n{'=' * 70}")
#                 config.logger.error(f"❌ GAS ĐÃ CHẾT (TIMEOUT > 35 phút)!")
#                 config.logger.error(f"{'=' * 70}")
#                 config.logger.error(f"   → Flag không đổi trong: {silence_duration / 60:.1f} phút")
#                 config.logger.error(f"   → Last flag value: {last_flag_value}")
#                 config.logger.error(f"   → Nguyên nhân: GAS chạy quá 30 phút hoặc crash đột ngột")
#
#                 # Kiểm tra progress
#                 current_progress = await check_counting_progress(worksheet)
#                 config.logger.error(f"   → Progress: {current_progress['completed']}/{current_progress['total']}")
#
#                 if current_progress['completed'] > initial_progress['completed']:
#                     delta_completed = current_progress['completed'] - initial_progress['completed']
#                     config.logger.warning(f"\n⚠️ GAS đã đếm được {delta_completed} rows trước khi crash")
#                     config.logger.warning(f"   → Còn lại: {current_progress['remaining']} rows")
#                 else:
#                     config.logger.error(f"   → Không có tiến độ nào được ghi nhận")
#
#                 # Cleanup flag
#                 try:
#                     worksheet.update_cell(config.FLAG_ROW, config.FLAG_COL, "COUNT_ERROR")
#                     config.logger.info(f"   ✓ Đã set flag = COUNT_ERROR")
#                 except Exception as cleanup_err:
#                     config.logger.warning(f"   ⚠️ Không thể cleanup flag: {cleanup_err}")
#
#                 return False
#
#         # Check các trạng thái khác
#         if flag_status == config.FLAG_ERROR_VALUE:
#             config.logger.error("\n❌ GAS báo lỗi!")
#             worksheet.update_cell(config.FLAG_ROW, config.FLAG_COL, "")
#             return False
#
#         if flag_status == config.FLAG_DONE_VALUE or flag_status == "COUNT_DONE":
#             config.logger.info(f"\n✅ GAS báo hoàn thành sau {elapsed:.1f}s!")
#             final_progress = await check_counting_progress(worksheet)
#
#             if final_progress['remaining'] == 0:
#                 worksheet.update_cell(config.FLAG_ROW, config.FLAG_COL, "")
#                 config.logger.info("\n✅✅✅ HOÀN THÀNH 100%!")
#                 return True
#             else:
#                 config.logger.warning(f"\n⚠️ Còn {final_progress['remaining']} rows thiếu")
#                 return False
#
#         if flag_status == "PARTIAL_DONE":
#             current_progress = await check_counting_progress(worksheet)
#             delta = current_progress['completed'] - last_progress['completed']
#             config.logger.info(f"\n⏰ Trigger timeout, đã xử lý: +{delta} rows")
#             config.logger.info(f"   Progress: {current_progress['completed']}/{current_progress['total']}")
#             last_progress = current_progress
#             last_flag_seen_time = time.time()  # Reset heartbeat
#             last_log_time = time.time()
#             await asyncio.sleep(10)
#             continue
#
#         # Log mỗi 60s
#         if time.time() - last_log_time >= 60:
#             current_progress = await check_counting_progress(worksheet)
#             delta = current_progress['completed'] - last_progress['completed']
#
#             # Format heartbeat info
#             heartbeat_info = ""
#             if last_flag_seen_time:
#                 silence = time.time() - last_flag_seen_time
#                 heartbeat_status = "✅" if silence < 300 else ("⚠️" if silence < 1200 else "❌")  # 5 phút / 20 phút
#                 heartbeat_info = f" | Last update: {silence / 60:.1f}m ago"
#
#             config.logger.info(
#                 f"⏳ {elapsed:.0f}s - Flag: {flag_status} - "
#                 f"Progress: {current_progress['completed']}/{current_progress['total']} (+{delta})"
#                 f"{heartbeat_info}"
#             )
#
#             last_progress = current_progress
#             last_log_time = time.time()
#
#     config.logger.error(f"\n❌ Timeout sau {max_wait_time}s!")
#     return False
#
#
# async def check_counting_progress(worksheet: Worksheet) -> Dict:
#     """Kiểm tra có bao nhiêu Done rows đã có Amount"""
#     all_data = worksheet.get_all_values()
#     total_done = 0
#     completed = 0
#     incomplete_rows = []
#
#     for idx, row in enumerate(all_data[config.ROW_HEADER + 1:], start=config.ROW_HEADER + 2):
#         try:
#             if len(row) <= max(config.COL_STATUS, config.COL_AMOUNT, config.COL_SOURCE):
#                 continue
#
#             status = row[config.COL_STATUS].strip() if len(row) > config.COL_STATUS else ""
#             amount_str = row[config.COL_AMOUNT].strip() if len(row) > config.COL_AMOUNT else ""
#             source = row[config.COL_SOURCE].strip() if len(row) > config.COL_SOURCE else ""
#
#             if status == config.STATUS_DONE and source:
#                 total_done += 1
#                 if amount_str and amount_str not in ["", "0"]:
#                     try:
#                         amount = int(str(amount_str).replace(',', '').strip())
#                         if amount > 0:
#                             completed += 1
#                         else:
#                             incomplete_rows.append(idx)
#                     except (ValueError, AttributeError):
#                         incomplete_rows.append(idx)
#                 else:
#                     incomplete_rows.append(idx)
#         except Exception as e:
#             config.logger.warning(f"Hàng {idx}: Lỗi đọc - {e}")
#             continue
#
#     return {
#         'total': total_done,
#         'completed': completed,
#         'remaining': total_done - completed,
#         'incomplete_rows': incomplete_rows
#     }
#
#
# # ============================================================================
# # BƯỚC 2: ĐỌC VÀ PHÂN NHÓM THÔNG MINH
# # ============================================================================
#
# def get_rows_to_group_smart(worksheet: Worksheet) -> tuple:
#     """Đọc dữ liệu và phân tích SD đã tạo"""
#     config.logger.info("\n" + "=" * 80)
#     config.logger.info("BƯỚC 2: Đọc dữ liệu và phân nhóm THÔNG MINH")
#     config.logger.info("=" * 80)
#
#     all_rows = worksheet.get_all_values()
#     folders_to_process = []
#     existing_sds = {}
#     data_rows = all_rows[config.ROW_HEADER + 1:]
#
#     for row_offset, row in enumerate(data_rows):
#         row_idx = config.ROW_HEADER + 2 + row_offset
#         try:
#             if len(row) <= config.COL_AMOUNT:
#                 continue
#
#             status = row[config.COL_STATUS].strip()
#             source_link = row[config.COL_SOURCE].strip()
#             amount_str = row[config.COL_AMOUNT].strip()
#             dest_link = row[config.COL_DESTINATION].strip() if len(row) > config.COL_DESTINATION else ""
#             name = row[config.COL_NAME].strip() if len(row) > config.COL_NAME else f"Row_{row_idx}"
#
#             # Xử lý Status = "Moved"
#             if status == config.STATUS_MOVED and dest_link:
#                 try:
#                     amount = int(amount_str.replace(',', ''))
#                     if dest_link not in existing_sds:
#                         existing_sds[dest_link] = {
#                             'total_items': 0,
#                             'rows': [],
#                             'sd_name': f"SD_{dest_link.split('/')[-1][:8]}"
#                         }
#                     existing_sds[dest_link]['total_items'] += amount
#                     existing_sds[dest_link]['rows'].append(row_idx)
#                 except ValueError:
#                     pass
#
#             # Xử lý Status = "Done"
#             elif status == config.STATUS_DONE and source_link:
#                 if not amount_str or amount_str in ["0", ""]:
#                     continue
#                 try:
#                     amount = int(amount_str.replace(',', ''))
#                     if amount > 0:
#                         folders_to_process.append({
#                             "name": name,
#                             "link": source_link,
#                             "amount": amount,
#                             "row_idx": row_idx
#                         })
#                 except ValueError:
#                     continue
#
#         except (IndexError, ValueError):
#             continue
#
#     config.logger.info(f"\nKẾT QUẢ:")
#     config.logger.info(f"Folders cần xử lý: {len(folders_to_process)}")
#     config.logger.info(f"Shared Drives đã tạo: {len(existing_sds)}")
#
#     if existing_sds:
#         config.logger.info(f"\nSD ĐÃ TẠO:")
#         for sd_url, sd_info in existing_sds.items():
#             remaining = config.MAX_FILE_COUNT - sd_info['total_items']
#             config.logger.info(
#                 f"{sd_info['sd_name']}: {sd_info['total_items']:,} items "
#                 f"({len(sd_info['rows'])} folders) - Còn: {remaining:,}"
#             )
#
#     return folders_to_process, existing_sds
#
#
# def group_folders_smart(folders_to_process: List[Dict], existing_sds: Dict, max_count: int) -> List[Dict]:
#     """Phân nhóm thông minh: ưu tiên SD đã tạo"""
#     config.logger.info(f"\n{'=' * 80}")
#     config.logger.info("PHÂN NHÓM THÔNG MINH")
#     config.logger.info(f"{'=' * 80}")
#
#     folders_to_process.sort(key=lambda x: x["amount"], reverse=True)
#     groups = []
#
#     # Chuẩn bị danh sách SD khả dụng
#     available_sds = []
#     for sd_url, sd_info in existing_sds.items():
#         remaining = max_count - sd_info['total_items']
#         if remaining > 0:
#             available_sds.append({
#                 'sd_url': sd_url,
#                 'sd_name': sd_info['sd_name'],
#                 'total_items': sd_info['total_items'],
#                 'remaining': remaining,
#                 'folders': []
#             })
#     available_sds.sort(key=lambda x: x['remaining'])
#
#     # Phân folders vào SD
#     remaining_folders = []
#     for folder in folders_to_process:
#         placed = False
#         for sd in available_sds:
#             if folder['amount'] <= sd['remaining']:
#                 sd['folders'].append(folder)
#                 sd['remaining'] -= folder['amount']
#                 placed = True
#                 break
#         if not placed:
#             remaining_folders.append(folder)
#
#     # Thêm SD đã sử dụng vào groups
#     for sd in available_sds:
#         if sd['folders']:
#             groups.append({
#                 'type': 'existing',
#                 'sd_url': sd['sd_url'],
#                 'sd_name': sd['sd_name'],
#                 'folders': sd['folders']
#             })
#
#     # Tạo SD mới cho folders còn lại
#     if remaining_folders:
#         new_sd_index = len(existing_sds) + 1
#         current_group = []
#         current_sum = 0
#
#         for folder in remaining_folders:
#             if current_sum + folder['amount'] <= max_count:
#                 current_group.append(folder)
#                 current_sum += folder['amount']
#             else:
#                 if current_group:
#                     groups.append({
#                         'type': 'new',
#                         'sd_name': f"1.1.0 Activation - Lưu trữ nghiệm thu_{new_sd_index:02d}",
#                         'folders': current_group
#                     })
#                     new_sd_index += 1
#                 current_group = [folder]
#                 current_sum = folder['amount']
#
#         if current_group:
#             groups.append({
#                 'type': 'new',
#                 'sd_name': f"1.1.0 Activation - Lưu trữ nghiệm thu_{new_sd_index:02d}",
#                 'folders': current_group
#             })
#
#     config.logger.info(f"\nKẾT QUẢ: {len(groups)} groups")
#     config.logger.info(f"Dùng SD có sẵn: {sum(1 for g in groups if g['type'] == 'existing')}")
#     config.logger.info(f"Tạo SD mới: {sum(1 for g in groups if g['type'] == 'new')}")
#
#     return groups
#
#
# # ============================================================================
# # BƯỚC 3: DRIVE API MOVE (FIXED vấn đề 1 và 9)
# # ============================================================================
#
# async def step_3_drive_api_move(groups: List[Dict], worksheet: Worksheet) -> bool:
#     """
#     Tạo SD mới và move folders
#     """
#     config.logger.info("\n" + "=" * 80)
#     config.logger.info("BƯỚC 3: Move folders (SAFE MODE)")
#     config.logger.info("=" * 80)
#
#     try:
#         mover = DriveAPIMover(config.credentials)
#
#         for group_index, group in enumerate(groups, 1):
#             group_type = group['type']
#             folders = group['folders']
#             sd_name = group['sd_name']
#             total_amount = sum(f['amount'] for f in folders)
#
#             success_count = 0
#             fail_count = 0
#
#             config.logger.info(f"\n{'=' * 60}")
#             config.logger.info(f"GROUP {group_index}/{len(groups)}: {sd_name}")
#             config.logger.info(f"  • Type: {'EXISTING' if group_type == 'existing' else 'NEW'}")
#             config.logger.info(f"  • Folders: {len(folders)}, Items: {total_amount:,}")
#
#             # Xác định SD destination
#             if group_type == 'existing':
#                 new_drive_url = group['sd_url']
#                 new_drive_id = new_drive_url.rstrip('/').split('/')[-1]
#                 config.logger.info(f"  ✓ Dùng SD có sẵn: {new_drive_id[:15]}...")
#             else:
#                 try:
#                     # Prefix bạn muốn dùng (có thể đặt ở config nếu muốn)
#                     prefix = "1.1.0 Activation - Lưu trữ nghiệm thu_"
#
#                     # Tìm index tiếp theo trên toàn bộ Shared Drives hiện có (pagination handled)
#                     next_index = mover.get_next_sd_index(prefix, pad=2)
#
#                     # Format tên SD mới
#                     new_sd_name = mover.format_sd_name_with_index(prefix, next_index, pad=2)
#
#                     config.logger.info(f"  → Tạo SD mới với tên: {new_sd_name}")
#
#                     new_drive = mover.create_shared_drive(
#                         name=new_sd_name,
#                         request_id=f"batch_{group_index}_{int(time.time())}"
#                     )
#                     new_drive_id = new_drive.get('id')
#                     new_drive_url = f"https://drive.google.com/drive/folders/{new_drive_id}"
#
#                     config.logger.info(f"  ✓ Đã tạo SD mới: {new_drive_id[:15]}...")
#                     # Gán sd_name để dùng trong summary logs
#                     sd_name = new_sd_name
#
#                 except Exception as e:
#                     config.logger.error(f"Lỗi tạo SD: {e}", exc_info=True)
#                     continue
#
#             # Move từng folder
#             for item_index, item in enumerate(folders, 1):
#                 config.logger.info(f"\n  [{item_index}/{len(folders)}] {item['name']} ({item['amount']:,} items)")
#
#                 try:
#                     source_id = item['link'].split('/')[-1]
#                     is_sd = mover.is_shared_drive(source_id)
#
#                     if is_sd:
#                         config.logger.info(f"    → Copy SD contents...")
#                         copied, total, failed = mover.copy_entire_shared_drive_contents(
#                             source_drive_id=source_id,
#                             destination_drive_id=new_drive_id,
#                             max_items=item['amount']
#                         )
#
#                         if failed > 0:
#                             success = True
#                             config.logger.warning(f"    ⚠️ Partial: Copied {copied}/{total} items ({failed} failed)")
#                         elif copied > 0:
#                             success = True
#                             config.logger.info(f"    ✅ Success: Copied {copied}/{total} items")
#                         else:
#                             success = False
#                             config.logger.error(f"    ❌ Failed: 0/{total} items copied")
#                     else:
#                         config.logger.info(f"    → Move folder...")
#                         file_info = mover.get_file_info(source_id)
#                         if not file_info:
#                             config.logger.error(f"Không lấy được info")
#                             fail_count += 1
#                             continue
#
#                         parent_id = file_info.get('parents', [None])[0]
#                         success = mover.move_to_shared_drive(
#                             file_id=source_id,
#                             source_parent_id=parent_id,
#                             destination_drive_id=new_drive_id
#                         )
#
#                     # UPDATE SHEET với error handling chi tiết
#                     try:
#                         cells = [
#                             Cell(row=item['row_idx'], col=config.COL_STATUS + 1,
#                                  value=config.STATUS_MOVED if success else config.STATUS_DONE),
#                             Cell(row=item['row_idx'], col=config.COL_DESTINATION + 1,
#                                  value=new_drive_url if success else "")
#                         ]
#                         worksheet.update_cells(cells)
#
#                         if success:
#                             config.logger.info(f"Done & updated sheet")
#                             success_count += 1
#                         else:
#                             config.logger.warning(f"Failed, sheet NOT updated")
#                             fail_count += 1
#
#                     except Exception as sheet_err:
#                         # ⭐ FIX vấn đề 9: Log chi tiết để recovery
#                         config.logger.error(f"LỖI UPDATE SHEET: {sheet_err}")
#                         config.logger.error(f"→ Row index: {item['row_idx']}")
#                         config.logger.error(f"→ Status cần ghi: {'Moved' if success else 'Done'}")
#                         config.logger.error(f"→ Destination cần ghi: {new_drive_url if success else 'N/A'}")
#                         config.logger.error(f"→ Folder name: {item['name']}")
#                         config.logger.error(f"→ Source link: {item['link']}")
#                         config.logger.error(f"CẦN UPDATE THỦ CÔNG!")
#
#                         # Vẫn đếm vào fail để tracking
#                         if success:
#                             success_count += 1
#                         else:
#                             fail_count += 1
#
#                 except Exception as e:
#                     config.logger.error(f"Lỗi: {e}")
#                     fail_count += 1
#                     continue
#
#                 await asyncio.sleep(0.5)
#
#             # SUMMARY REPORT cho group
#             config.logger.info(f"\n{'=' * 60}")
#             config.logger.info(f"📊 GROUP {group_index} SUMMARY:")
#             config.logger.info(f"  • Success: {success_count}/{len(folders)}")
#             config.logger.info(f"  • Failed: {fail_count}/{len(folders)}")
#             config.logger.info(f"  • Destination: {new_drive_url}")
#             config.logger.info(f"{'=' * 60}")
#
#         return True
#
#     except Exception as e:
#         config.logger.critical(f"\nLỖI NGHIÊM TRỌNG: {e}", exc_info=True)
#         return False
#
#
# # ============================================================================
# # MAIN
# # ============================================================================
#
# async def main():
#     config.logger.info("\n" + "=" * 80)
#     config.logger.info("🚀 BẮT ĐẦU QUY TRÌNH - SMART GROUPING MODE")
#     config.logger.info("=" * 80)
#
#     start_time = time.time()
#
#     try:
#         sheet_handler = SheetHandler(config.credentials)
#         worksheet = sheet_handler.open_by_id(config.SPREADSHEET_ID, config.SHEET_NAME)
#         config.logger.info(f"✓ Đã kết nối sheet")
#
#         # BƯỚC 1: Đếm files với 5 RETRIES
#         max_retry_counting = 5
#         counting_success = False
#
#         for retry_attempt in range(max_retry_counting):
#             if retry_attempt > 0:
#                 config.logger.warning(f"\n{'=' * 80}")
#                 config.logger.warning(f"🔄 RETRY COUNTING - Lần {retry_attempt + 1}/{max_retry_counting}")
#                 config.logger.warning(f"   Nguyên nhân: GAS crash hoặc timeout")
#                 config.logger.warning(f"{'=' * 80}")
#                 config.logger.info(f"⏳ Đợi 30s trước khi retry...")
#                 await asyncio.sleep(30)
#
#             if await step_1_trigger_gas_counting(sheet_handler, worksheet):
#                 counting_success = True
#                 break
#             else:
#                 config.logger.error(f"\n❌ Lần thử {retry_attempt + 1}/{max_retry_counting} thất bại")
#
#                 if retry_attempt < max_retry_counting - 1:
#                     config.logger.info(f"   → Sẽ thử lại sau 30s...")
#
#         if not counting_success:
#             config.logger.error(f"\n{'=' * 80}")
#             config.logger.error(f"❌❌❌ ĐẾM FILES THẤT BẠI SAU {max_retry_counting} LẦN THỬ!")
#             config.logger.error(f"{'=' * 80}")
#             config.logger.error("   → Vui lòng kiểm tra:")
#             config.logger.error("      1. GAS code có lỗi?")
#             config.logger.error("      2. SD có quá nhiều files (>500k)?")
#             config.logger.error("      3. Google API quota?")
#             config.logger.error("      4. 'Thời gian chạy JavaScript đã thoát đột ngột'?")
#             return
#
#         folders_to_process, existing_sds = get_rows_to_group_smart(worksheet)
#
#         if not folders_to_process:
#             config.logger.warning("\n⚠️ Không có folders mới để xử lý!")
#             return
#
#         groups = group_folders_smart(folders_to_process, existing_sds, config.MAX_FILE_COUNT)
#
#         if not groups:
#             config.logger.warning("\n⚠️ Không thể tạo group!")
#             return
#
#         success = await step_3_drive_api_move(groups, worksheet)
#
#         # Tổng kết
#         elapsed = time.time() - start_time
#         config.logger.info("\n" + "=" * 80)
#         config.logger.info("✅ HOÀN TẤT!" if success else "⚠️ HOÀN TẤT VỚI LỖI")
#         config.logger.info(f"⏱️  Thời gian: {elapsed / 60:.1f} phút")
#         config.logger.info("=" * 80)
#
#     except KeyboardInterrupt:
#         config.logger.info("\n⚠️ Dừng bởi người dùng")
#     except Exception as e:
#         config.logger.critical(f"\n❌ LỖI: {e}", exc_info=True)
#     finally:
#         config.logger.info("\n👋 Kết thúc\n")
#
#
# if __name__ == "__main__":
#     from telegram_handler import TelegramHandler
#
#     telegram_handler = TelegramHandler(
#         token=config.TELEGRAM_BOT_TOKEN,
#         process_callback=main
#     )
#     telegram_handler.run()
#


import asyncio
import requests
import time
import config
from typing import List, Dict, Any
from gspread import Cell, Worksheet
from sheet_handler import SheetHandler
from drive_api_mover import DriveAPIMover

# Global variable để lưu telegram handler instance
telegram_handler_instance = None


def set_telegram_handler(handler):
    """Set global telegram handler instance"""
    global telegram_handler_instance
    telegram_handler_instance = handler


async def send_telegram_status(message: str):
    """Helper function để gửi status update lên Telegram"""
    global telegram_handler_instance
    if telegram_handler_instance and telegram_handler_instance.status_message:
        try:
            await telegram_handler_instance.update_status(message)
        except Exception as e:
            config.logger.warning(f"Không thể gửi status lên Telegram: {e}")


def check_cancelled():
    """Kiểm tra xem có bị cancel không"""
    global telegram_handler_instance
    if telegram_handler_instance and telegram_handler_instance.is_cancelled:
        config.logger.warning("Phát hiện cancel request, dừng xử lý...")
        raise asyncio.CancelledError("User requested cancellation")


# ============================================================================
# BƯỚC 1: TRIGGER GAS VÀ CHỜ ĐẾM XONG
# ============================================================================

async def step_1_trigger_gas_counting(sheet_handler: SheetHandler, worksheet: Worksheet) -> bool:
    """
    Trigger GAS counting với heartbeat detection và retry 5 lần
    """
    config.logger.info("=" * 80)
    config.logger.info("BƯỚC 1: Kích hoạt GAS TRIGGER để đếm files (30p limit)")
    config.logger.info("=" * 80)

    await send_telegram_status(
        "<b>BƯỚC 1: BẮT ĐẦU ĐẾM FILES</b>\n\n"
        "Đang kích hoạt Google Apps Script để đếm số lượng files...\n"
        "Quá trình này có thể mất 5-30 phút tùy thuộc vào số lượng thư mục."
    )

    # Kiểm tra progress ban đầu
    config.logger.info("\nKiểm tra progress hiện tại...")
    initial_progress = await check_counting_progress(worksheet)
    config.logger.info(f"   • Tổng Done rows: {initial_progress['total']}")
    config.logger.info(f"   • Đã có Amount: {initial_progress['completed']}")
    config.logger.info(f"   • Còn thiếu: {initial_progress['remaining']}")

    if initial_progress['remaining'] == 0 and initial_progress['total'] > 0:
        config.logger.info("\nĐÃ HOÀN THÀNH 100%!")
        worksheet.update_cell(config.FLAG_ROW, config.FLAG_COL, "")
        await send_telegram_status(
            "<b>BƯỚC 1: HOÀN THÀNH</b>\n\n"
            "Tất cả các files đã được đếm trước đó.\n"
            f"Tổng số: {initial_progress['total']} hàng"
        )
        return True

    if initial_progress['completed'] > 0:
        config.logger.info(f"\nĐã có {initial_progress['completed']} rows được đếm trước đó")
        await send_telegram_status(
            "<b>BƯỚC 1: ĐANG ĐẾM FILES</b>\n\n"
            f"Đã có: {initial_progress['completed']}/{initial_progress['total']} hàng\n"
            f"Còn lại: {initial_progress['remaining']} hàng\n\n"
            "Đang tiếp tục đếm..."
        )

    # Gọi GAS để tạo trigger
    config.logger.info("\nGọi GAS để tạo trigger...")
    check_cancelled()

    try:
        response = requests.get(f"{config.GAS_WEBAPP_URL}?action=start", timeout=30)

        if response.status_code != 200:
            config.logger.error(f"HTTP Error: Status {response.status_code}")
            await send_telegram_status(
                "<b>LỖI: KHÔNG THỂ KẾT NỐI GAS</b>\n\n"
                f"HTTP Status: {response.status_code}\n"
                "Vui lòng kiểm tra GAS Web App URL"
            )
            return False

        try:
            result = response.json()
            if result.get('status') != 'success':
                config.logger.error(f"GAS trả về lỗi: {result.get('message', 'Unknown error')}")
                await send_telegram_status(
                    "<b>LỖI: GAS TRẢ VỀ LỖI</b>\n\n"
                    f"Message: {result.get('message', 'Unknown error')}"
                )
                return False

            config.logger.info(f"✓ {result.get('message', 'Trigger created')}")

        except ValueError as json_err:
            config.logger.error(f"Lỗi parse JSON: {json_err}")
            return False

    except requests.exceptions.Timeout:
        config.logger.error(f"Timeout khi gọi GAS (>30s)")
        await send_telegram_status(
            "<b>LỖI: TIMEOUT KẾT NỐI GAS</b>\n\n"
            "Không nhận được phản hồi sau 30 giây.\n"
            "Vui lòng kiểm tra kết nối mạng."
        )
        return False
    except requests.exceptions.RequestException as e:
        config.logger.error(f"Lỗi khi gọi GAS: {e}")
        return False

    # HEARTBEAT DETECTION
    config.logger.info("\nBắt đầu polling flag với HEARTBEAT detection...")
    max_wait_time = 7200  # 2 giờ
    start_time = time.time()
    check_interval = 30  # 30 giây
    last_log_time = start_time
    last_progress = initial_progress

    heartbeat_timeout = 35 * 60  # 35 phút
    last_flag_value = None
    last_flag_seen_time = None
    last_telegram_update = start_time

    while time.time() - start_time < max_wait_time:
        check_cancelled()  # Kiểm tra cancel request
        await asyncio.sleep(check_interval)
        elapsed = time.time() - start_time

        try:
            flag_value = worksheet.cell(config.FLAG_ROW, config.FLAG_COL).value
        except Exception as e:
            config.logger.warning(f"Lỗi đọc flag: {e}")
            continue

        # PARSE FLAG STATUS
        flag_status = str(flag_value).strip() if flag_value else ""

        if flag_value and "_" in str(flag_value):
            try:
                parts = str(flag_value).split("_", 1)
                if len(parts) > 1 and parts[1].isdigit():
                    flag_status = parts[0]
            except (ValueError, IndexError):
                pass

        # TRACK HEARTBEAT
        if flag_value != last_flag_value:
            last_flag_value = flag_value
            last_flag_seen_time = time.time()
            config.logger.debug(f"Heartbeat: Flag updated to '{flag_value}'")

        # DETECT GAS CRASH
        if last_flag_seen_time and flag_status == "RUNNING":
            silence_duration = time.time() - last_flag_seen_time

            if silence_duration > heartbeat_timeout:
                config.logger.error(f"\n{'=' * 70}")
                config.logger.error(f"GAS ĐÃ CHẾT (TIMEOUT > 35 phút)!")
                config.logger.error(f"{'=' * 70}")

                current_progress = await check_counting_progress(worksheet)

                await send_telegram_status(
                    "<b>LỖI: GAS TIMEOUT</b>\n\n"
                    f"GAS không phản hồi trong {silence_duration / 60:.1f} phút\n"
                    f"Progress: {current_progress['completed']}/{current_progress['total']}\n\n"
                    "Nguyên nhân: GAS chạy quá 30 phút hoặc crash"
                )

                try:
                    worksheet.update_cell(config.FLAG_ROW, config.FLAG_COL, "COUNT_ERROR")
                except Exception:
                    pass

                return False

        # Check các trạng thái khác
        if flag_status == config.FLAG_ERROR_VALUE:
            config.logger.error("\nGAS báo lỗi!")
            worksheet.update_cell(config.FLAG_ROW, config.FLAG_COL, "")
            await send_telegram_status(
                "<b>LỖI: GAS BÁO LỖI</b>\n\n"
                "GAS trả về trạng thái lỗi.\n"
                "Kiểm tra logs của GAS để biết chi tiết."
            )
            return False

        if flag_status == config.FLAG_DONE_VALUE or flag_status == "COUNT_DONE":
            config.logger.info(f"\nGAS báo hoàn thành sau {elapsed:.1f}s!")
            final_progress = await check_counting_progress(worksheet)

            if final_progress['remaining'] == 0:
                worksheet.update_cell(config.FLAG_ROW, config.FLAG_COL, "")
                config.logger.info("\nHOÀN THÀNH 100%!")
                await send_telegram_status(
                    "<b>BƯỚC 1: HOÀN THÀNH</b>\n\n"
                    f"Đã đếm xong {final_progress['total']} hàng\n"
                    f"Thời gian: {elapsed / 60:.1f} phút"
                )
                return True
            else:
                config.logger.warning(f"\nCòn {final_progress['remaining']} rows thiếu")
                await send_telegram_status(
                    "<b>CẢNH BÁO: ĐẾM CHƯA ĐẦY ĐỦ</b>\n\n"
                    f"Còn {final_progress['remaining']} hàng chưa có số lượng"
                )
                return False

        if flag_status == "PARTIAL_DONE":
            current_progress = await check_counting_progress(worksheet)
            delta = current_progress['completed'] - last_progress['completed']
            config.logger.info(f"\nTrigger timeout, đã xử lý: +{delta} rows")
            last_progress = current_progress
            last_flag_seen_time = time.time()
            last_log_time = time.time()

            await send_telegram_status(
                "<b>ĐANG ĐẾM FILES...</b>\n\n"
                f"Tiến độ: {current_progress['completed']}/{current_progress['total']}\n"
                f"Vừa xử lý: +{delta} hàng\n"
                f"Thời gian: {elapsed / 60:.1f} phút"
            )

            await asyncio.sleep(10)
            continue

        # Update telegram mỗi 2 phút
        if time.time() - last_telegram_update >= 120:
            current_progress = await check_counting_progress(worksheet)
            delta = current_progress['completed'] - last_progress['completed']

            await send_telegram_status(
                "<b>ĐANG ĐẾM FILES...</b>\n\n"
                f"Tiến độ: {current_progress['completed']}/{current_progress['total']}\n"
                f"Thêm mới: +{delta} hàng\n"
                f"Thời gian: {elapsed / 60:.1f} phút\n\n"
                "Quá trình vẫn đang chạy, vui lòng chờ..."
            )

            last_telegram_update = time.time()
            last_progress = current_progress

        # Log mỗi 60s
        if time.time() - last_log_time >= 60:
            current_progress = await check_counting_progress(worksheet)
            delta = current_progress['completed'] - last_progress['completed']

            heartbeat_info = ""
            if last_flag_seen_time:
                silence = time.time() - last_flag_seen_time
                heartbeat_info = f" | Last update: {silence / 60:.1f}m ago"

            config.logger.info(
                f"{elapsed:.0f}s - Flag: {flag_status} - "
                f"Progress: {current_progress['completed']}/{current_progress['total']} (+{delta})"
                f"{heartbeat_info}"
            )

            last_progress = current_progress
            last_log_time = time.time()

    config.logger.error(f"\nTimeout sau {max_wait_time}s!")
    await send_telegram_status(
        "<b>LỖI: TIMEOUT</b>\n\n"
        f"Quá trình đếm vượt quá {max_wait_time / 60:.0f} phút"
    )
    return False


async def check_counting_progress(worksheet: Worksheet) -> Dict:
    """Kiểm tra có bao nhiêu Done rows đã có Amount"""
    all_data = worksheet.get_all_values()
    total_done = 0
    completed = 0
    incomplete_rows = []

    for idx, row in enumerate(all_data[config.ROW_HEADER + 1:], start=config.ROW_HEADER + 2):
        try:
            if len(row) <= max(config.COL_STATUS, config.COL_AMOUNT, config.COL_SOURCE):
                continue

            status = row[config.COL_STATUS].strip() if len(row) > config.COL_STATUS else ""
            amount_str = row[config.COL_AMOUNT].strip() if len(row) > config.COL_AMOUNT else ""
            source = row[config.COL_SOURCE].strip() if len(row) > config.COL_SOURCE else ""

            if status == config.STATUS_DONE and source:
                total_done += 1
                if amount_str and amount_str not in ["", "0"]:
                    try:
                        amount = int(str(amount_str).replace(',', '').strip())
                        if amount > 0:
                            completed += 1
                        else:
                            incomplete_rows.append(idx)
                    except (ValueError, AttributeError):
                        incomplete_rows.append(idx)
                else:
                    incomplete_rows.append(idx)
        except Exception as e:
            config.logger.warning(f"Hàng {idx}: Lỗi đọc - {e}")
            continue

    return {
        'total': total_done,
        'completed': completed,
        'remaining': total_done - completed,
        'incomplete_rows': incomplete_rows
    }


# ============================================================================
# BƯỚC 2: ĐỌC VÀ PHÂN NHÓM THÔNG MINH
# ============================================================================

def get_rows_to_group_smart(worksheet: Worksheet) -> tuple:
    """Đọc dữ liệu và phân tích SD đã tạo"""
    config.logger.info("\n" + "=" * 80)
    config.logger.info("BƯỚC 2: Đọc dữ liệu và phân nhóm THÔNG MINH")
    config.logger.info("=" * 80)

    all_rows = worksheet.get_all_values()
    folders_to_process = []
    existing_sds = {}
    data_rows = all_rows[config.ROW_HEADER + 1:]

    for row_offset, row in enumerate(data_rows):
        row_idx = config.ROW_HEADER + 2 + row_offset
        try:
            if len(row) <= config.COL_AMOUNT:
                continue

            status = row[config.COL_STATUS].strip()
            source_link = row[config.COL_SOURCE].strip()
            amount_str = row[config.COL_AMOUNT].strip()
            dest_link = row[config.COL_DESTINATION].strip() if len(row) > config.COL_DESTINATION else ""
            name = row[config.COL_NAME].strip() if len(row) > config.COL_NAME else f"Row_{row_idx}"

            # Xử lý Status = "Moved"
            if status == config.STATUS_MOVED and dest_link:
                try:
                    amount = int(amount_str.replace(',', ''))
                    if dest_link not in existing_sds:
                        existing_sds[dest_link] = {
                            'total_items': 0,
                            'rows': [],
                            'sd_name': f"SD_{dest_link.split('/')[-1][:8]}"
                        }
                    existing_sds[dest_link]['total_items'] += amount
                    existing_sds[dest_link]['rows'].append(row_idx)
                except ValueError:
                    pass

            # Xử lý Status = "Done"
            elif status == config.STATUS_DONE and source_link:
                if not amount_str or amount_str in ["0", ""]:
                    continue
                try:
                    amount = int(amount_str.replace(',', ''))
                    if amount > 0:
                        folders_to_process.append({
                            "name": name,
                            "link": source_link,
                            "amount": amount,
                            "row_idx": row_idx
                        })
                except ValueError:
                    continue

        except (IndexError, ValueError):
            continue

    config.logger.info(f"\nKẾT QUẢ:")
    config.logger.info(f"Folders cần xử lý: {len(folders_to_process)}")
    config.logger.info(f"Shared Drives đã tạo: {len(existing_sds)}")

    return folders_to_process, existing_sds


def group_folders_smart(folders_to_process: List[Dict], existing_sds: Dict, max_count: int) -> List[Dict]:
    """Phân nhóm thông minh: ưu tiên SD đã tạo"""
    config.logger.info(f"\n{'=' * 80}")
    config.logger.info("PHÂN NHÓM THÔNG MINH")
    config.logger.info(f"{'=' * 80}")

    folders_to_process.sort(key=lambda x: x["amount"], reverse=True)
    groups = []

    # Chuẩn bị danh sách SD khả dụng
    available_sds = []
    for sd_url, sd_info in existing_sds.items():
        remaining = max_count - sd_info['total_items']
        if remaining > 0:
            available_sds.append({
                'sd_url': sd_url,
                'sd_name': sd_info['sd_name'],
                'total_items': sd_info['total_items'],
                'remaining': remaining,
                'folders': []
            })
    available_sds.sort(key=lambda x: x['remaining'])

    # Phân folders vào SD
    remaining_folders = []
    for folder in folders_to_process:
        placed = False
        for sd in available_sds:
            if folder['amount'] <= sd['remaining']:
                sd['folders'].append(folder)
                sd['remaining'] -= folder['amount']
                placed = True
                break
        if not placed:
            remaining_folders.append(folder)

    # Thêm SD đã sử dụng vào groups
    for sd in available_sds:
        if sd['folders']:
            groups.append({
                'type': 'existing',
                'sd_url': sd['sd_url'],
                'sd_name': sd['sd_name'],
                'folders': sd['folders']
            })

    # Tạo SD mới cho folders còn lại
    if remaining_folders:
        new_sd_index = len(existing_sds) + 1
        current_group = []
        current_sum = 0

        for folder in remaining_folders:
            if current_sum + folder['amount'] <= max_count:
                current_group.append(folder)
                current_sum += folder['amount']
            else:
                if current_group:
                    groups.append({
                        'type': 'new',
                        'sd_name': f"1.1.0 Activation - Lưu trữ nghiệm thu_{new_sd_index:02d}",
                        'folders': current_group
                    })
                    new_sd_index += 1
                current_group = [folder]
                current_sum = folder['amount']

        if current_group:
            groups.append({
                'type': 'new',
                'sd_name': f"1.1.0 Activation - Lưu trữ nghiệm thu_{new_sd_index:02d}",
                'folders': current_group
            })

    config.logger.info(f"\nKẾT QUẢ: {len(groups)} groups")
    config.logger.info(f"Dùng SD có sẵn: {sum(1 for g in groups if g['type'] == 'existing')}")
    config.logger.info(f"Tạo SD mới: {sum(1 for g in groups if g['type'] == 'new')}")

    return groups


# ============================================================================
# BƯỚC 3: DRIVE API MOVE
# ============================================================================

async def step_3_drive_api_move(groups: List[Dict], worksheet: Worksheet) -> bool:
    """
    Tạo SD mới và move folders với Telegram updates
    """
    config.logger.info("\n" + "=" * 80)
    config.logger.info("BƯỚC 3: Move folders (SAFE MODE)")
    config.logger.info("=" * 80)

    await send_telegram_status(
        "<b>BƯỚC 3: BẮT ĐẦU DI CHUYỂN THỦ MỤC</b>\n\n"
        f"Tổng số nhóm: {len(groups)}\n"
        "Đang bắt đầu quá trình di chuyển..."
    )

    try:
        mover = DriveAPIMover(config.credentials)

        for group_index, group in enumerate(groups, 1):
            check_cancelled()  # Kiểm tra cancel request

            group_type = group['type']
            folders = group['folders']
            sd_name = group['sd_name']
            total_amount = sum(f['amount'] for f in folders)

            success_count = 0
            fail_count = 0

            config.logger.info(f"\n{'=' * 60}")
            config.logger.info(f"GROUP {group_index}/{len(groups)}: {sd_name}")

            await send_telegram_status(
                f"<b>ĐANG XỬ LÝ NHÓM {group_index}/{len(groups)}</b>\n\n"
                f"Tên: {sd_name}\n"
                f"Loại: {'Sử dụng SD có sẵn' if group_type == 'existing' else 'Tạo SD mới'}\n"
                f"Số thư mục: {len(folders)}\n"
                f"Tổng files: {total_amount:,}"
            )

            # Xác định SD destination
            if group_type == 'existing':
                new_drive_url = group['sd_url']
                new_drive_id = new_drive_url.rstrip('/').split('/')[-1]
                config.logger.info(f"  ✓ Dùng SD có sẵn: {new_drive_id[:15]}...")
            else:
                try:
                    prefix = "1.1.0 Activation - Lưu trữ nghiệm thu_"
                    next_index = mover.get_next_sd_index(prefix, pad=2)
                    new_sd_name = mover.format_sd_name_with_index(prefix, next_index, pad=2)

                    config.logger.info(f"  → Tạo SD mới với tên: {new_sd_name}")

                    new_drive = mover.create_shared_drive(
                        name=new_sd_name,
                        request_id=f"batch_{group_index}_{int(time.time())}"
                    )
                    new_drive_id = new_drive.get('id')
                    new_drive_url = f"https://drive.google.com/drive/folders/{new_drive_id}"

                    config.logger.info(f"  ✓ Đã tạo SD mới: {new_drive_id[:15]}...")
                    sd_name = new_sd_name

                except Exception as e:
                    config.logger.error(f"Lỗi tạo SD: {e}", exc_info=True)
                    await send_telegram_status(
                        f"<b>LỖI TẠO SHARED DRIVE</b>\n\n"
                        f"Nhóm {group_index}: {sd_name}\n"
                        f"Lỗi: {str(e)[:100]}"
                    )
                    continue

            # Move từng folder
            for item_index, item in enumerate(folders, 1):
                check_cancelled()  # Kiểm tra cancel request

                config.logger.info(f"\n  [{item_index}/{len(folders)}] {item['name']} ({item['amount']:,} items)")

                # Update telegram mỗi 5 items
                if item_index % 5 == 1 or item_index == len(folders):
                    await send_telegram_status(
                        f"<b>NHÓM {group_index}/{len(groups)}</b>\n\n"
                        f"Đang xử lý: {item_index}/{len(folders)} thư mục\n"
                        f"Thành công: {success_count}\n"
                        f"Thất bại: {fail_count}\n\n"
                        f"Thư mục hiện tại: {item['name'][:50]}"
                    )

                try:
                    source_id = item['link'].split('/')[-1]
                    is_sd = mover.is_shared_drive(source_id)

                    if is_sd:
                        config.logger.info(f"    → Copy SD contents...")
                        copied, total, failed = mover.copy_entire_shared_drive_contents(
                            source_drive_id=source_id,
                            destination_drive_id=new_drive_id,
                            max_items=item['amount']
                        )

                        if failed > 0:
                            success = True
                            config.logger.warning(f"    ⚠ Partial: Copied {copied}/{total} items ({failed} failed)")
                        elif copied > 0:
                            success = True
                            config.logger.info(f"    ✓ Success: Copied {copied}/{total} items")
                        else:
                            success = False
                            config.logger.error(f"    ✗ Failed: 0/{total} items copied")
                    else:
                        config.logger.info(f"    → Move folder...")
                        file_info = mover.get_file_info(source_id)
                        if not file_info:
                            config.logger.error(f"Không lấy được info")
                            fail_count += 1
                            continue

                        parent_id = file_info.get('parents', [None])[0]
                        success = mover.move_to_shared_drive(
                            file_id=source_id,
                            source_parent_id=parent_id,
                            destination_drive_id=new_drive_id
                        )

                    # UPDATE SHEET
                    try:
                        cells = [
                            Cell(row=item['row_idx'], col=config.COL_STATUS + 1,
                                 value=config.STATUS_MOVED if success else config.STATUS_DONE),
                            Cell(row=item['row_idx'], col=config.COL_DESTINATION + 1,
                                 value=new_drive_url if success else "")
                        ]
                        worksheet.update_cells(cells)

                        if success:
                            config.logger.info(f"Done & updated sheet")
                            success_count += 1
                        else:
                            config.logger.warning(f"Failed, sheet NOT updated")
                            fail_count += 1

                    except Exception as sheet_err:
                        config.logger.error(f"LỖI UPDATE SHEET: {sheet_err}")
                        config.logger.error(f"→ Row index: {item['row_idx']}")
                        config.logger.error(f"→ Status cần ghi: {'Moved' if success else 'Done'}")
                        config.logger.error(f"→ Destination cần ghi: {new_drive_url if success else 'N/A'}")
                        config.logger.error(f"CẦN UPDATE THỦ CÔNG!")

                        if success:
                            success_count += 1
                        else:
                            fail_count += 1

                except Exception as e:
                    config.logger.error(f"Lỗi: {e}")
                    fail_count += 1
                    continue

                await asyncio.sleep(0.5)

            # SUMMARY REPORT
            config.logger.info(f"\n{'=' * 60}")
            config.logger.info(f"GROUP {group_index} SUMMARY:")
            config.logger.info(f"  • Success: {success_count}/{len(folders)}")
            config.logger.info(f"  • Failed: {fail_count}/{len(folders)}")

            await send_telegram_status(
                f"<b>HOÀN THÀNH NHÓM {group_index}/{len(groups)}</b>\n\n"
                f"Tên: {sd_name[:40]}\n"
                f"Thành công: {success_count}/{len(folders)}\n"
                f"Thất bại: {fail_count}/{len(folders)}"
            )

        await send_telegram_status(
            "<b>BƯỚC 3: HOÀN THÀNH</b>\n\n"
            f"Đã xử lý {len(groups)} nhóm\n"
            "Tất cả thư mục đã được di chuyển."
        )

        return True

    except Exception as e:
        config.logger.critical(f"\nLỖI NGHIÊM TRỌNG: {e}", exc_info=True)
        await send_telegram_status(
            "<b>LỖI NGHIÊM TRỌNG TRONG BƯỚC 3</b>\n\n"
            f"Chi tiết: {str(e)[:200]}\n\n"
            "Kiểm tra logs để biết thêm thông tin."
        )
        return False


# ============================================================================
# MAIN
# ============================================================================

async def main():
    config.logger.info("\n" + "=" * 80)
    config.logger.info("BẮT ĐẦU QUY TRÌNH - SMART GROUPING MODE")
    config.logger.info("=" * 80)

    start_time = time.time()

    try:
        sheet_handler = SheetHandler(config.credentials)
        worksheet = sheet_handler.open_by_id(config.SPREADSHEET_ID, config.SHEET_NAME)
        config.logger.info(f"✓ Đã kết nối sheet")

        await send_telegram_status(
            "<b>KẾT NỐI THÀNH CÔNG</b>\n\n"
            "Đã kết nối Google Sheet\n"
            "Bắt đầu quy trình xử lý..."
        )

        # BƯỚC 1: Đếm files với 5 RETRIES
        max_retry_counting = 5
        counting_success = False

        for retry_attempt in range(max_retry_counting):
            check_cancelled()  # Kiểm tra cancel

            if retry_attempt > 0:
                config.logger.warning(f"\n{'=' * 80}")
                config.logger.warning(f"RETRY COUNTING - Lần {retry_attempt + 1}/{max_retry_counting}")
                config.logger.warning(f"{'=' * 80}")

                await send_telegram_status(
                    f"<b>THỬ LẠI ĐẾM FILES - Lần {retry_attempt + 1}/{max_retry_counting}</b>\n\n"
                    "Lần trước thất bại, đang thử lại...\n"
                    "Đợi 30 giây trước khi bắt đầu..."
                )

                config.logger.info(f"Đợi 30s trước khi retry...")
                await asyncio.sleep(30)

            if await step_1_trigger_gas_counting(sheet_handler, worksheet):
                counting_success = True
                break
            else:
                config.logger.error(f"\nLần thử {retry_attempt + 1}/{max_retry_counting} thất bại")

                if retry_attempt < max_retry_counting - 1:
                    config.logger.info(f"   → Sẽ thử lại sau 30s...")

        if not counting_success:
            config.logger.error(f"\n{'=' * 80}")
            config.logger.error(f"ĐẾM FILES THẤT BẠI SAU {max_retry_counting} LẦN THỬ!")
            config.logger.error(f"{'=' * 80}")

            await send_telegram_status(
                f"<b>THẤT BẠI: ĐẾM FILES</b>\n\n"
                f"Đã thử {max_retry_counting} lần nhưng vẫn thất bại.\n\n"
                "Vui lòng kiểm tra:\n"
                "- GAS code có lỗi?\n"
                "- SD có quá nhiều files (hơn 500k)?\n"
                "- Google API quota?\n"
                "- Logs của Google Apps Script"
            )
            return

        await send_telegram_status(
            "<b>BƯỚC 2: PHÂN TÍCH DỮ LIỆU</b>\n\n"
            "Đang đọc dữ liệu và phân nhóm thư mục..."
        )

        folders_to_process, existing_sds = get_rows_to_group_smart(worksheet)

        if not folders_to_process:
            config.logger.warning("\nKhông có folders mới để xử lý!")
            await send_telegram_status(
                "<b>KHÔNG CÓ THƯ MỤC CẦN XỬ LÝ</b>\n\n"
                "Tất cả các thư mục đã được xử lý trước đó."
            )
            return

        await send_telegram_status(
            "<b>BƯỚC 2: HOÀN THÀNH</b>\n\n"
            f"Tìm thấy {len(folders_to_process)} thư mục cần xử lý\n"
            f"Có {len(existing_sds)} Shared Drives đã tạo trước đó\n\n"
            "Đang tạo kế hoạch phân nhóm..."
        )

        groups = group_folders_smart(folders_to_process, existing_sds, config.MAX_FILE_COUNT)

        if not groups:
            config.logger.warning("\nKhông thể tạo group!")
            await send_telegram_status(
                "<b>LỖI: KHÔNG THỂ TẠO NHÓM</b>\n\n"
                "Không thể phân nhóm các thư mục.\n"
                "Kiểm tra dữ liệu trong sheet."
            )
            return

        await send_telegram_status(
            "<b>KẾ HOẠCH PHÂN NHÓM</b>\n\n"
            f"Tổng số nhóm: {len(groups)}\n"
            f"Sử dụng SD có sẵn: {sum(1 for g in groups if g['type'] == 'existing')}\n"
            f"Tạo SD mới: {sum(1 for g in groups if g['type'] == 'new')}\n\n"
            "Bắt đầu di chuyển thư mục..."
        )

        success = await step_3_drive_api_move(groups, worksheet)

        # Tổng kết
        elapsed = time.time() - start_time
        config.logger.info("\n" + "=" * 80)
        config.logger.info("HOÀN TẤT!" if success else "HOÀN TẤT VỚI LỖI")
        config.logger.info(f"Thời gian: {elapsed / 60:.1f} phút")
        config.logger.info("=" * 80)

        if success:
            await send_telegram_status(
                "<b>HOÀN TẤT TẤT CẢ CÁC BƯỚC</b>\n\n"
                f"Thời gian thực hiện: {elapsed / 60:.1f} phút\n"
                f"Đã xử lý: {len(folders_to_process)} thư mục\n"
                f"Tạo/Sử dụng: {len(groups)} Shared Drives\n\n"
                "Kiểm tra sheet để xem kết quả chi tiết."
            )
        else:
            await send_telegram_status(
                "<b>HOÀN TẤT VỚI MỘT SỐ LỖI</b>\n\n"
                f"Thời gian: {elapsed / 60:.1f} phút\n\n"
                "Một số thư mục có thể chưa được xử lý.\n"
                "Kiểm tra logs và sheet để biết chi tiết."
            )

    except asyncio.CancelledError:
        config.logger.info("\nDừng bởi người dùng")
        await send_telegram_status(
            "<b>ĐÃ DỪNG BỞI NGƯỜI DÙNG</b>\n\n"
            "Tiến trình đã được dừng theo yêu cầu.\n"
            "Kiểm tra sheet để xác minh trạng thái."
        )
        raise  # Re-raise để telegram handler xử lý
    except KeyboardInterrupt:
        config.logger.info("\nDừng bởi người dùng")
        await send_telegram_status(
            "<b>ĐÃ DỪNG BỞI NGƯỜI DÙNG</b>\n\n"
            "Tiến trình đã được dừng (Ctrl+C)."
        )
    except Exception as e:
        config.logger.critical(f"\nLỖI: {e}", exc_info=True)
        await send_telegram_status(
            "<b>LỖI NGHIÊM TRỌNG</b>\n\n"
            f"Chi tiết: {str(e)[:200]}\n\n"
            "Kiểm tra logs để biết đầy đủ thông tin."
        )
    finally:
        config.logger.info("\nKết thúc\n")


if __name__ == "__main__":
    from telegram_handler import TelegramHandler

    telegram_handler = TelegramHandler(
        token=config.TELEGRAM_BOT_TOKEN,
        process_callback=main
    )

    # Set global telegram handler instance
    set_telegram_handler(telegram_handler)

    telegram_handler.run()