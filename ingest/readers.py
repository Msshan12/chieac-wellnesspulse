import csv
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

import pandas as pd


class ImportProblem(ValueError):
    """An actionable message safe to display without any uploaded values."""


def read_upload(upload) -> pd.DataFrame:
    """Read the first worksheet or delimited text, preserving identifiers as strings."""
    data = upload.getvalue()
    if not data:
        raise ImportProblem("The file is empty. Choose an export with a header and bookings.")
    suffix = Path(upload.name).suffix.lower()
    try:
        if suffix == ".xlsx":
            with ZipFile(BytesIO(data)) as workbook:
                if sum(item.file_size for item in workbook.infolist()) > 200_000_000:
                    raise ImportProblem("This workbook is too large. Export the attendance sheet as CSV.")
            frame = pd.read_excel(BytesIO(data), dtype=str, keep_default_na=False, header=None)
        elif suffix == ".csv":
            for encoding in ("utf-8-sig", "cp1252", "latin-1"):
                try:
                    text = data.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            if "\x00" in text:
                raise ImportProblem("Save the spreadsheet as UTF-8 CSV or XLSX and try again.")
            header = text.splitlines()[0]
            separator = max(",;\t", key=lambda char: len(next(csv.reader([header], delimiter=char))))
            frame = pd.read_csv(
                StringIO(text), sep=separator, dtype=str, keep_default_na=False,
                header=None, skip_blank_lines=False,
            )
        else:
            raise ImportProblem("Choose a CSV or XLSX file.")
    except ImportProblem:
        raise
    except Exception:
        raise ImportProblem(
            "We couldn't read this file. Check its format, header row and column counts."
        ) from None

    if len(frame) < 2 or len(frame.columns) < 2:
        raise ImportProblem("Include a header row and at least one record in separate columns.")
    names = frame.iloc[0].fillna("").str.strip()
    if names.eq("").any() or names.str.casefold().duplicated().any():
        raise ImportProblem("Give each column a unique, nonempty heading and remove blank columns.")
    frame = frame.iloc[1:].fillna("").copy()
    frame.columns = names.tolist()
    frame.index = frame.index + 1  # Sheet row numbers start at 2.
    return frame
