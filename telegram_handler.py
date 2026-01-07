# from telegram import Update
# from telegram.ext import Application, CommandHandler, ContextTypes
# import config
# from typing import Callable, Awaitable
# import asyncio
#
#
# class TelegramHandler:
#
#     def __init__(self, token: str, process_callback: Callable[[], Awaitable[None]]):
#         """
#         Initialize Telegram bot
#
#         Args:
#             token: Telegram bot token
#             process_callback: Async function to call when /counter_process is triggered
#         """
#         self.token = token
#         self.process_callback = process_callback
#         self.app = Application.builder().token(token).build()
#         self.processing_task = None
#         self.is_cancelled = False
#
#         # Register command handlers
#         self.app.add_handler(CommandHandler("counter_process", self.process_command))
#         self.app.add_handler(CommandHandler("counter_cancel", self.cancel_command))
#
#         config.logger.info("TelegramHandler initialized")
#
#     async def process_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
#         """
#         Process command - Run the callback function
#
#         Workflow:
#         1. Send initial status message
#         2. Call the callback function
#         3. Update message with results or errors
#         """
#         user = update.effective_user
#         config.logger.info(f"User {user.id} ({user.username}) started processing")
#
#         # Kiểm tra nếu đang chạy
#         if self.processing_task and not self.processing_task.done():
#             await update.message.reply_text(
#                 "⚠️ <b>Processing already running!</b>\n\n"
#                 "Use /counter_cancel to stop the current process.",
#                 parse_mode='HTML'
#             )
#             return
#
#         # Reset cancel flag
#         self.is_cancelled = False
#
#         # Send initial message
#         msg = await update.message.reply_text(
#             "🚀 <b>Starting automatic processing...</b>\n\n"
#             "This process will:\n"
#             "1️⃣ Count files for 'Done' status rows\n"
#             "2️⃣ Group folders (smart grouping)\n"
#             "3️⃣ Create shared drives\n"
#             "4️⃣ Move folders to shared drives\n"
#             "5️⃣ Update sheet with results\n\n"
#             "⏳ Please wait, this may take several minutes...\n\n"
#             "💡 Use /counter_cancel to stop this process",
#             parse_mode='HTML'
#         )
#
#         try:
#             # Tạo task để có thể cancel
#             self.processing_task = asyncio.create_task(self.process_callback())
#
#             # Chờ task hoàn thành
#             await self.processing_task
#
#             # Kiểm tra nếu bị cancel
#             if self.is_cancelled:
#                 await msg.edit_text(
#                     "🛑 <b>Tác vụ buộc dừng</b>\n\n"
#                     "Tác vụ buộc dừng bởi người dùng.\n\n"
#                     "⚠️ Cảnh báo:\n"
#                     "• Một số files/folders có thể đã được di chuyển\n"
#                     "• Sheet sẽ không hoàn toàn được cập nhật\n"
#                     "• Kiểm tra trạng thái của sheet thủ công\n\n"
#                     "💡 Chạy /counter_process lại để bắt đầu với những files/folders còn lại.",
#                     parse_mode='HTML'
#                 )
#                 return
#
#             # ✅ Success message
#             await msg.edit_text(
#                 "✅ <b>Xử lý hoàn tất!</b>\n\n"
#                 "<b>Tổng kết:</b>\n"
#                 "• Tất cả các bước thực hiện thành công\n",
#                 parse_mode='HTML'
#             )
#
#         except asyncio.CancelledError:
#             config.logger.error("Processing TERMINATED by user!")
#             await msg.edit_text(
#                 "🛑 <b>Process Terminated</b>\n\n"
#                 "The process was forcefully stopped by user.\n\n"
#                 "⚠️ Warning:\n"
#                 "• Some folders may have been moved\n"
#                 "• Sheet may not be fully updated\n"
#                 "• Check the sheet status manually\n\n"
#                 "💡 Run /counter_process again to continue with remaining folders.",
#                 parse_mode='HTML'
#             )
#
#         except Exception as e:
#             error_message = str(e)
#             config.logger.error(f"Error in process command: {e}", exc_info=True)
#
#             # ⭐⭐⭐ PHÂN LOẠI LỖI VÀ GỬI TELEGRAM ⭐⭐⭐
#
#             # Lỗi GAS counting
#             if "ĐẾM FILES THẤT BẠI" in error_message or "COUNT" in error_message.upper():
#                 await msg.edit_text(
#                     "❌ <b>Counting Failed</b>\n\n"
#                     "<b>What happened:</b>\n"
#                     "• GAS failed to count files after 5 retries\n"
#                     "• This may be due to:\n"
#                     "  - Google Apps Script timeout\n"
#                     "  - Folder has >500k files\n"
#                     "  - API quota exceeded\n"
#                     "  - Network issues\n\n"
#                     "<b>📋 Recommended actions:</b>\n"
#                     "1️⃣ Check GAS execution logs\n"
#                     "2️⃣ Verify folder sizes\n"
#                     "3️⃣ Wait a few minutes and try /counter_process again\n"
#                     "4️⃣ Split large folders if needed\n\n"
#                     "<b>🔍 Error details:</b>\n"
#                     f"```\n{error_message[:200]}\n```",
#                     parse_mode='HTML'
#                 )
#
#             # Lỗi kết nối sheet
#             elif "SHEET" in error_message.upper() or "PERMISSION" in error_message.upper():
#                 await msg.edit_text(
#                     "❌ <b>Sheet Connection Failed</b>\n\n"
#                     "<b>What happened:</b>\n"
#                     "• Cannot access Google Sheet\n"
#                     "• Possible causes:\n"
#                     "  - Sheet was deleted/moved\n"
#                     "  - Permission denied\n"
#                     "  - Network timeout\n\n"
#                     "<b>📋 Recommended actions:</b>\n"
#                     "1️⃣ Verify sheet still exists\n"
#                     "2️⃣ Check service account has edit permission\n"
#                     "3️⃣ Verify SPREADSHEET_ID in config\n"
#                     "4️⃣ Try /counter_process again\n\n"
#                     "<b>🔍 Error details:</b>\n"
#                     f"```\n{error_message[:200]}\n```",
#                     parse_mode='HTML'
#                 )
#
#             # Lỗi Drive API (move/create SD)
#             elif "DRIVE" in error_message.upper() or "API" in error_message.upper():
#                 await msg.edit_text(
#                     "❌ <b>Drive API Error</b>\n\n"
#                     "<b>What happened:</b>\n"
#                     "• Error during folder move or SD creation\n"
#                     "• Possible causes:\n"
#                     "  - API quota exceeded\n"
#                     "  - Permission denied\n"
#                     "  - Network timeout\n"
#                     "  - Invalid folder ID\n\n"
#                     "<b>📋 Recommended actions:</b>\n"
#                     "1️⃣ Check Google Drive API quota\n"
#                     "2️⃣ Verify service account has Shared Drive admin rights\n"
#                     "3️⃣ Check folder links are valid\n"
#                     "4️⃣ Wait a few minutes for quota reset\n"
#                     "5️⃣ Try /counter_process again\n\n"
#                     "<b>🔍 Error details:</b>\n"
#                     f"```\n{error_message[:200]}\n```",
#                     parse_mode='HTML'
#                 )
#
#             # Lỗi chưa phân loại
#             else:
#                 await msg.edit_text(
#                     "❌ <b>Unexpected Error Occurred</b>\n\n"
#                     "<b>What happened:</b>\n"
#                     "• An unexpected error occurred during processing\n\n"
#                     "<b>📋 Recommended actions:</b>\n"
#                     "1️⃣ Check the full logs for details\n"
#                     "2️⃣ Verify all configurations\n"
#                     "3️⃣ Try /counter_process again\n"
#                     "4️⃣ Contact support if issue persists\n\n"
#                     "<b>🔍 Error details:</b>\n"
#                     f"```\n{error_message[:300]}\n```\n\n"
#                     "💡 Full error logged to console",
#                     parse_mode='HTML'
#                 )
#
#         finally:
#             self.processing_task = None
#
#     async def cancel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
#         """
#         Cancel command - Terminate the current processing immediately
#         """
#         user = update.effective_user
#         config.logger.info(f"User {user.id} ({user.username}) requested cancellation")
#
#         # Kiểm tra nếu có process đang chạy
#         if self.processing_task and not self.processing_task.done():
#             self.is_cancelled = True
#             self.processing_task.cancel()
#
#             await update.message.reply_text(
#                 "🛑 <b>Tác vụ bị chấm dứt</b>\n\n"
#                 "Tác vụ này bị buộc dưừng.\n\n"
#                 "⚠️ Warning: This may leave data in an inconsistent state.\n"
#                 "Check the sheet manually to verify the status.",
#                 parse_mode='HTML'
#             )
#             config.logger.error("Processing TERMINATED by user request!")
#         else:
#             await update.message.reply_text(
#                 "ℹ️ <b>Không có tác vụ đang hoạt động</b>\n\n"
#                 "Không có tác vụ nào đang được xử lý.\n\n"
#                 "Sử dụng /counter_process để bắt đầu một tác vụ mới.",
#                 parse_mode='HTML'
#             )
#
#     def run(self):
#         """Start the bot with polling"""
#         config.logger.info("Starting Telegram bot...")
#         config.logger.info("Bot is ready and waiting for commands")
#
#         try:
#             self.app.run_polling(
#                 allowed_updates=Update.ALL_TYPES,
#                 drop_pending_updates=True
#             )
#         except KeyboardInterrupt:
#             config.logger.info("Bot stopped by user")
#         except Exception as e:
#             config.logger.error(f"Bot error: {e}", exc_info=True)
#             raise


from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import config
from typing import Callable, Awaitable
import asyncio


class TelegramHandler:

    def __init__(self, token: str, process_callback: Callable[[], Awaitable[None]]):
        """
        Initialize Telegram bot

        Args:
            token: Telegram bot token
            process_callback: Async function to call when /counter_process is triggered
        """
        self.token = token
        self.process_callback = process_callback
        self.app = Application.builder().token(token).build()
        self.processing_task = None
        self.is_cancelled = False
        self.status_message = None  # Lưu message để update liên tục

        # Register command handlers
        self.app.add_handler(CommandHandler("counter_process", self.process_command))
        self.app.add_handler(CommandHandler("counter_cancel", self.cancel_command))

        config.logger.info("TelegramHandler initialized")

    async def update_status(self, text: str):
        """Helper function để update status message"""
        try:
            if self.status_message:
                await self.status_message.edit_text(text, parse_mode='HTML')
        except Exception as e:
            config.logger.warning(f"Không thể update status message: {e}")

    async def process_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Process command - Run the callback function with live status updates
        """
        user = update.effective_user
        config.logger.info(f"User {user.id} ({user.username}) started processing")

        # Kiểm tra nếu đang chạy
        if self.processing_task and not self.processing_task.done():
            await update.message.reply_text(
                "<b>CẢNH BÁO: Đã có tiến trình đang chạy!</b>\n\n"
                "Sử dụng /counter_cancel để dừng tiến trình hiện tại.",
                parse_mode='HTML'
            )
            return

        # Reset cancel flag
        self.is_cancelled = False

        # Send initial message
        self.status_message = await update.message.reply_text(
            "<b>BẮT ĐẦU XỬ LÝ TỰ ĐỘNG...</b>\n\n"
            "Tiến trình sẽ thực hiện:\n"
            "1. Đếm số lượng files cho các hàng 'Done'\n"
            "2. Phân nhóm thư mục (smart grouping)\n"
            "3. Tạo Shared Drives\n"
            "4. Di chuyển thư mục vào Shared Drives\n"
            "5. Cập nhật sheet với kết quả\n\n"
            "Vui lòng chờ, quá trình có thể mất vài phút...\n\n"
            "Sử dụng /counter_cancel để dừng tiến trình",
            parse_mode='HTML'
        )

        try:
            # Tạo task để có thể cancel
            self.processing_task = asyncio.create_task(
                self.run_with_status_updates(self.process_callback)
            )

            # Chờ task hoàn thành
            await self.processing_task

            # Kiểm tra nếu bị cancel
            if self.is_cancelled:
                await self.update_status(
                    "<b>TÁC VỤ ĐÃ DỪNG</b>\n\n"
                    "Tác vụ đã bị dừng bởi người dùng.\n\n"
                    "Cảnh báo:\n"
                    "- Một số files/folders có thể đã được di chuyển\n"
                    "- Sheet có thể chưa được cập nhật hoàn toàn\n"
                    "- Kiểm tra trạng thái sheet thủ công\n\n"
                    "Chạy /counter_process lại để tiếp tục với các files/folders còn lại."
                )
                return

            # Success message
            await self.update_status(
                "<b>XỬ LÝ HOÀN TẤT!</b>\n\n"
                "Tất cả các bước đã thực hiện thành công.\n"
                "Kiểm tra sheet để xem kết quả chi tiết."
            )

        except asyncio.CancelledError:
            config.logger.error("Processing TERMINATED by user!")
            await self.update_status(
                "<b>TÁC VỤ BỊ DỪNG KHẨN CẤP</b>\n\n"
                "Tiến trình đã bị dừng khẩn cấp bởi người dùng.\n\n"
                "Cảnh báo:\n"
                "- Một số thư mục có thể đã được di chuyển\n"
                "- Sheet có thể chưa được cập nhật hoàn toàn\n"
                "- Kiểm tra trạng thái sheet thủ công\n\n"
                "Chạy /counter_process lại để tiếp tục với các thư mục còn lại."
            )

        except Exception as e:
            error_message = str(e)
            config.logger.error(f"Error in process command: {e}", exc_info=True)

            # Phân loại lỗi và gửi Telegram
            if "ĐẾM FILES THẤT BẠI" in error_message or "COUNT" in error_message.upper():
                await self.update_status(
                    "<b>LỖI: ĐẾM FILES THẤT BẠI</b>\n\n"
                    "Điều gì đã xảy ra:\n"
                    "- GAS không thể đếm files sau 5 lần thử\n"
                    "- Nguyên nhân có thể là:\n"
                    "  * Google Apps Script timeout\n"
                    "  * Thư mục có hơn 500k files\n"
                    "  * Vượt quá API quota\n"
                    "  * Lỗi mạng\n\n"
                    "Khuyến nghị:\n"
                    "1. Kiểm tra logs của GAS\n"
                    "2. Xác minh kích thước thư mục\n"
                    "3. Đợi vài phút rồi thử /counter_process lại\n"
                    "4. Chia nhỏ thư mục lớn nếu cần\n\n"
                    f"Chi tiết lỗi:\n{error_message[:200]}"
                )

            elif "SHEET" in error_message.upper() or "PERMISSION" in error_message.upper():
                await self.update_status(
                    "<b>LỖI: KẾT NỐI SHEET THẤT BẠI</b>\n\n"
                    "Điều gì đã xảy ra:\n"
                    "- Không thể truy cập Google Sheet\n"
                    "- Nguyên nhân có thể là:\n"
                    "  * Sheet bị xóa/di chuyển\n"
                    "  * Không có quyền truy cập\n"
                    "  * Timeout kết nối\n\n"
                    "Khuyến nghị:\n"
                    "1. Xác minh sheet vẫn tồn tại\n"
                    "2. Kiểm tra service account có quyền edit\n"
                    "3. Xác minh SPREADSHEET_ID trong config\n"
                    "4. Thử /counter_process lại\n\n"
                    f"Chi tiết lỗi:\n{error_message[:200]}"
                )

            elif "DRIVE" in error_message.upper() or "API" in error_message.upper():
                await self.update_status(
                    "<b>LỖI: DRIVE API</b>\n\n"
                    "Điều gì đã xảy ra:\n"
                    "- Lỗi khi di chuyển thư mục hoặc tạo SD\n"
                    "- Nguyên nhân có thể là:\n"
                    "  * Vượt quá API quota\n"
                    "  * Không có quyền truy cập\n"
                    "  * Timeout kết nối\n"
                    "  * ID thư mục không hợp lệ\n\n"
                    "Khuyến nghị:\n"
                    "1. Kiểm tra Google Drive API quota\n"
                    "2. Xác minh service account có quyền admin Shared Drive\n"
                    "3. Kiểm tra links thư mục hợp lệ\n"
                    "4. Đợi vài phút để quota reset\n"
                    "5. Thử /counter_process lại\n\n"
                    f"Chi tiết lỗi:\n{error_message[:200]}"
                )

            else:
                await self.update_status(
                    "<b>LỖI KHÔNG XÁC ĐỊNH</b>\n\n"
                    "Điều gì đã xảy ra:\n"
                    "- Có lỗi không mong muốn xảy ra trong quá trình xử lý\n\n"
                    "Khuyến nghị:\n"
                    "1. Kiểm tra logs đầy đủ để biết chi tiết\n"
                    "2. Xác minh tất cả cấu hình\n"
                    "3. Thử /counter_process lại\n"
                    "4. Liên hệ hỗ trợ nếu vấn đề vẫn tiếp diễn\n\n"
                    f"Chi tiết lỗi:\n{error_message[:300]}\n\n"
                    "Lỗi đầy đủ đã được ghi vào console"
                )

        finally:
            self.processing_task = None
            self.status_message = None

    async def run_with_status_updates(self, callback):
        """Wrapper để chạy callback với status updates định kỳ"""
        # Tạo task riêng để update status
        status_task = asyncio.create_task(self.periodic_status_update())

        try:
            # Chạy callback chính
            await callback()
        finally:
            # Dừng status update task
            status_task.cancel()
            try:
                await status_task
            except asyncio.CancelledError:
                pass

    async def periodic_status_update(self):
        """Update status message định kỳ mỗi 60 giây"""
        await asyncio.sleep(60)  # Đợi 60s trước lần update đầu

        while True:
            try:
                if not self.is_cancelled:
                    await self.update_status(
                        "<b>ĐANG XỬ LÝ...</b>\n\n"
                        "Tiến trình vẫn đang chạy.\n"
                        "Vui lòng chờ hoặc sử dụng /counter_cancel để dừng.\n\n"
                        f"Thời gian chạy: {self.get_elapsed_time()}"
                    )
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                break
            except Exception as e:
                config.logger.warning(f"Lỗi periodic update: {e}")
                await asyncio.sleep(60)

    def get_elapsed_time(self):
        """Helper để tính thời gian đã chạy"""
        # Bạn có thể implement logic tính thời gian ở đây
        return "đang tính..."

    async def cancel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Cancel command - Terminate the current processing immediately
        """
        user = update.effective_user
        config.logger.info(f"User {user.id} ({user.username}) requested cancellation")

        # Kiểm tra nếu có process đang chạy
        if self.processing_task and not self.processing_task.done():
            self.is_cancelled = True
            self.processing_task.cancel()

            await update.message.reply_text(
                "<b>ĐANG DỪNG TÁC VỤ...</b>\n\n"
                "Yêu cầu dừng đã được ghi nhận.\n"
                "Tiến trình sẽ dừng trong giây lát.\n\n"
                "Cảnh báo: Điều này có thể để lại dữ liệu chưa hoàn chỉnh.\n"
                "Kiểm tra sheet thủ công để xác minh trạng thái.",
                parse_mode='HTML'
            )
            config.logger.warning("Processing CANCELLATION requested by user!")
        else:
            await update.message.reply_text(
                "<b>KHÔNG CÓ TÁC VỤ ĐANG CHẠY</b>\n\n"
                "Hiện tại không có tiến trình nào đang được xử lý.\n\n"
                "Sử dụng /counter_process để bắt đầu tiến trình mới.",
                parse_mode='HTML'
            )

    def run(self):
        """Start the bot with polling"""
        config.logger.info("Starting Telegram bot...")
        config.logger.info("Bot is ready and waiting for commands")

        try:
            self.app.run_polling(
                allowed_updates=Update.ALL_TYPES,
                drop_pending_updates=True
            )
        except KeyboardInterrupt:
            config.logger.info("Bot stopped by user")
        except Exception as e:
            config.logger.error(f"Bot error: {e}", exc_info=True)
            raise