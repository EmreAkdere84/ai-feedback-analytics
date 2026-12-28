"""Reading the uploaded CSV file and writing the result CSV."""

import csv
import io
from dataclasses import dataclass

TEXT_COLUMNS = ("bewertung", "text", "review", "kommentar", "feedback")
MAX_ROWS = 2000


class CsvError(ValueError):
    """The upload cannot be used. The message is shown to the user (German)."""


@dataclass
class Table:
    columns: list[str]
    rows: list[list[str]]
    text_index: int
    skipped: int  # rows without any review text


def decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        # German Excel often saves CSV files in the Windows encoding.
        return data.decode("cp1252", errors="replace")


def detect_delimiter(header_line: str) -> str:
    for delimiter in (";", "\t", ","):
        if delimiter in header_line:
            return delimiter
    # Only one column: use a character that never occurs in normal text,
    # so commas inside a review do not split it.
    return "\x1f"


def read_table(data: bytes) -> Table:
    # Text files never contain zero bytes. Excel workbooks and UTF-16 files do
    # and would otherwise be "analyzed" as unreadable characters.
    if b"\x00" in data:
        raise CsvError("Die Datei ist keine CSV-Textdatei. Bitte als 'CSV UTF-8' speichern.")
    text = decode(data)
    if not text.strip():
        raise CsvError("Die Datei ist leer.")

    delimiter = detect_delimiter(text.lstrip().splitlines()[0])
    try:
        reader = csv.reader(io.StringIO(text.lstrip(), newline=""), delimiter=delimiter)
        records = [record for record in reader if any(cell.strip() for cell in record)]
    except csv.Error as error:
        raise CsvError("Die Datei ist keine gültige CSV-Datei.") from error

    # A file that consists only of delimiters has no record left at this point.
    if not records:
        raise CsvError("Die Datei ist leer.")

    columns = [name.strip() for name in records[0]]
    lowered = [name.lower() for name in columns]
    text_index = next((lowered.index(n) for n in TEXT_COLUMNS if n in lowered), None)
    if text_index is None:
        if len(columns) != 1:
            raise CsvError(
                "Keine Textspalte gefunden. Bitte eine Spalte 'bewertung' oder 'text' verwenden."
            )
        text_index = 0

    rows, skipped = [], 0
    for record in records[1:]:
        # Give every row the same number of cells as the header.
        row = (record + [""] * len(columns))[: len(columns)]
        if row[text_index].strip():
            rows.append(row)
        else:
            skipped += 1

    if not rows:
        raise CsvError("Die Datei enthält keine Bewertungen.")
    if len(rows) > MAX_ROWS:
        raise CsvError(f"Zu viele Zeilen: höchstens {MAX_ROWS} Bewertungen pro Datei.")
    return Table(columns, rows, text_index, skipped)


def safe_cell(value: str) -> str:
    """Stop spreadsheet programs from running a review as a formula."""
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def write_result(table: Table, predictions) -> bytes:
    """Original columns plus sentiment and confidence, readable by German Excel."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter=";")
    writer.writerow([safe_cell(c) for c in table.columns] + ["stimmung", "konfidenz"])
    for row, prediction in zip(table.rows, predictions, strict=True):
        confidence = f"{prediction.confidence:.2f}".replace(".", ",")
        writer.writerow([safe_cell(c) for c in row] + [prediction.label, confidence])
    return output.getvalue().encode("utf-8-sig")
