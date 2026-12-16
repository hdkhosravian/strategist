"""Review selected tab-separated rows while preserving original Persian cells."""
import re

from .policy import mechanism, text


_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩−", "01234567890123456789-")


def _amount(original):
    value = original.strip().translate(_DIGITS)
    # Accept only one consistent thousands separator. Never drop decimal points or units.
    if not re.fullmatch(r"[+-]?(?:[0-9]+|[0-9]{1,3}([,٬])[0-9]{3}(?:\1[0-9]{3})*)", value):
        raise ValueError("Expected a whole amount with consistent thousands separators")
    return int(value.replace("٬", "").replace(",", ""))


def review_table(require_receipt, *, pages, page_count, row_count, headers, key_column, value_column):
    if (type(page_count) is not int or not 1 <= page_count <= 10000
            or type(row_count) is not int or row_count < 1 or not isinstance(pages, list)):
        raise ValueError("Declare the page and row counts and supply the selected pages")
    if not isinstance(headers, list) or not headers:
        raise ValueError("Supply the original header lines including units")
    for line in headers:
        if len(text(line, "header").splitlines()) != 1:
            raise ValueError("Provide each header on a separate line")
    labels = headers[-1].split("\t")
    width = len(labels)
    if (any(type(i) is not int or not 0 <= i < width for i in (key_column, value_column))
            or key_column == value_column):
        raise ValueError("Select distinct row key and value columns in the last header")
    text(labels[key_column], "key column label")
    text(labels[value_column], "value column label")

    numbers, refs, locators, keys = set(), set(), set(), set()
    cells, source = [], None
    for page in pages:
        if not isinstance(page, dict) or page.keys() != {"number", "reader_id", "capture"}:
            raise ValueError("Each page requires its number, reader ID and original capture")
        number, ref, capture = page["number"], page["reader_id"], page["capture"]
        require_receipt(ref, capture)
        locator = capture["locator"]
        if (type(number) is not int or not 1 <= number <= page_count or number in numbers
                or ref in refs or mechanism(locator) in locators):
            raise ValueError("Duplicate or invalid page, receipt or locator")
        numbers.add(number)
        refs.add(ref)
        locators.add(mechanism(locator))
        identity = {k: capture[k] for k in ("url", "issuer", "title", "access", "tab_id", "document_id")}
        if source is not None and source != identity:
            raise ValueError("Pages must come from the same document, tab, issuer and access context")
        source = identity
        # Chromium may include a layout newline before a selected table.
        # Preserve internal blank rows, tabs and every original cell.
        lines = capture["excerpt"].strip("\r\n").splitlines()
        if lines[:len(headers)] != headers or len(lines) == len(headers):
            raise ValueError("Missing rows or changed table headers")
        for index, line in enumerate(lines[len(headers):], 1):
            values = line.split("\t")
            if len(values) != width:
                raise ValueError("Row width differs from the declared header")
            row_key = mechanism(values[key_column])
            if row_key in keys:
                raise ValueError("Duplicate row key across selected rows")
            keys.add(row_key)
            original = values[value_column]
            cells.append(dict(page=number, locator=locator, row=index, column=value_column,
                              key=values[key_column], original=original, amount=_amount(original)))

    missing = sorted(set(range(1, page_count + 1)) - numbers)
    complete = not missing and len(cells) == row_count
    return dict(coverage=f"{len(numbers)}/{page_count}", missing_pages=missing, row_count=len(cells),
                expected_rows=row_count, headers=headers, cells=sorted(cells, key=lambda x: x["page"]),
                total=sum(cell["amount"] for cell in cells) if complete else None,
                verified=False, origin="local_receipts" if source else "no_receipts",
                access=source["access"] if source else None, coverage_declared=True)
