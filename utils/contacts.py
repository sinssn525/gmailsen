import re

import openpyxl

EMAIL_PATTERN = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")


def load_contacts(excel_path: str) -> list[dict]:
    """读取 Excel 联系人表，返回标准化字典列表。"""
    wb = openpyxl.load_workbook(excel_path, data_only=True)
    ws = wb.active

    contacts = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not any(cell is not None and str(cell).strip() for cell in row):
            continue

        name = str(row[0]).strip() if row[0] else ""
        email = str(row[1]).strip() if row[1] else ""
        company = str(row[2]).strip() if len(row) > 2 and row[2] else ""
        country = str(row[3]).strip() if len(row) > 3 and row[3] else ""

        if not name or not email:
            continue
        if not EMAIL_PATTERN.match(email):
            continue

        contacts.append(
            {"name": name, "email": email, "company": company, "country": country}
        )

    return contacts
