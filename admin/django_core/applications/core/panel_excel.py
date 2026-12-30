"""Write large panel exports incrementally instead of retaining a cell grid."""
from itertools import chain, islice

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def write_sheet(response, title, headers, rows):
    book = Workbook(write_only=True)
    sheet = book.create_sheet(title=title)
    sheet.sheet_view.rightToLeft = True
    sheet.freeze_panes = "A2"
    rows = iter(rows)
    # Write-only mode needs widths before the first row.
    sample = list(islice(rows, 100))
    for index, values in enumerate(zip(headers, *sample), 1):
        longest = max(len(str(value or "")) for value in values)
        sheet.column_dimensions[get_column_letter(index)].width = min(60, max(12, longest + 3))

    font = Font(bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="4472C4")
    align = Alignment(horizontal="center", vertical="center")
    heading = []
    for value in headers:
        cell = WriteOnlyCell(sheet, value=value)
        cell.font, cell.fill, cell.alignment = font, fill, align
        heading.append(cell)
    sheet.append(heading)
    for row in chain(sample, rows):
        cells = []
        for value in row:
            if isinstance(value, str) and value.startswith("="):
                value = WriteOnlyCell(sheet, value=value)
                value.data_type = "s"
            cells.append(value)
        sheet.append(cells)
    book.save(response)
    return response
