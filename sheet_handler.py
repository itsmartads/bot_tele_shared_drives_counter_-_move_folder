import gspread
from typing import List, Any
from gspread import Cell, Worksheet
from google.oauth2.service_account import Credentials
import config


class SheetHandler:
    def __init__(self, credentials: Credentials):
        self.client = gspread.authorize(credentials=credentials)
        self.sheet = None
        self.worksheet = None

    def open_by_id(self, sheet_id: str, worksheet_name: str = None) -> Worksheet:
        self.sheet = self.client.open_by_key(sheet_id)
        self.worksheet = (
            self.sheet.worksheet(worksheet_name)
            if worksheet_name else self.sheet.sheet1
        )
        config.logger.info("✓ Mở Sheet bằng Id thành công")
        return self.worksheet

    def open_by_name(self, sheet_name: str, worksheet_name: str = None) -> Worksheet:
        self.sheet = self.client.open(sheet_name)
        self.worksheet = (
            self.sheet.worksheet(worksheet_name)
            if worksheet_name else self.sheet.sheet1
        )
        config.logger.info("✓ Mở Sheet bằng Name thành công")
        return self.worksheet

    def get_all(self) -> List[List[str]]:
        return self.worksheet.get_all_values()

    def get_row(self, row: int) -> List[str]:
        return self.worksheet.row_values(row)

    def get_col(self, col: int) -> List[str]:
        return self.worksheet.col_values(col)

    def get_cell(self, row: int, col: int) -> str:
        return self.worksheet.cell(row, col).value

    def update_cell(self, row: int, col: int, value: Any) -> None:
        self.worksheet.update_cell(row, col, value)

    def append_row(self, row_data: List[Any]) -> None:
        self.worksheet.append_row(row_data)

    def update_range(self, cell_range: str, values: List[List[Any]]) -> None:
        self.worksheet.update(cell_range, values)

    def find(self, keyword: str) -> Cell:
        return self.worksheet.find(keyword)

    def find_all(self, keyword: str) -> List[Cell]:
        return self.worksheet.findall(keyword)
