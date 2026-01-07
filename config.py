import os
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
import logging

# Logging
LOG_LEVEL = "INFO"
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment
load_dotenv()

# Telegram & Google Config
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
GROUP_CHAT_ID = os.getenv("GROUP_CHAT_ID", "")
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID", "")
SHEET_NAME = os.getenv("SHEET_NAME", "")
GAS_WEBAPP_URL = os.getenv("GAS_WEBAPP_URL", "")
IMPERSONATED_USER = os.getenv("IMPERSONATED_USER", "")

# Google API Scopes
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

# Credentials
credentials = Credentials.from_service_account_file(
    "service_account.json",
    scopes=SCOPES,
    subject=IMPERSONATED_USER
)

# Drive Limits
MIN_FILE_COUNT = 460000
MAX_FILE_COUNT = 499000

# Status Values
STATUS_DONE = "Done"
STATUS_NOT_YET = "Not Yet"
STATUS_MOVED = "Moved"

# Sheet Column Indices (0-based for Python)
ROW_HEADER = 0
COL_NAME = 1
COL_STATUS = 2
COL_SOURCE = 3
COL_AMOUNT = 4
COL_DESTINATION = 5

# Flag Configuration
FLAG_COL = 7  # Column G (0-based index 6)
FLAG_ROW = 1  # Row 1
FLAG_DONE_VALUE = "COUNT_DONE"
FLAG_ERROR_VALUE = "COUNT_ERROR"
