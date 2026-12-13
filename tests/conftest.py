import csv
import io
import zipfile
from pathlib import Path

import pytest

from fintriage.data.to_parquet import COLUMNS

# (date received, product, issue, sub-issue, narrative, company response)
# Small fake archive: covers the 2017 and 2023 product renames, a duplicated narrative,
# redaction patterns, a leaked email, an empty and a blank narrative.
ROWS = [
    (
        '2015-03-10',
        'Credit reporting',
        'Incorrect information on credit report',
        '',
        'My report is wrong. XXXX',
        'Closed with explanation',
    ),
    ('2015-06-01', 'Mortgage', 'Loan servicing', '', '', 'Closed'),
    (
        '2017-04-22',
        'Credit reporting',
        'Incorrect information on credit report',
        '',
        '',
        'Closed with explanation',
    ),
    (
        '2023-08-25',
        'Credit reporting, credit repair services, or other personal consumer reports',
        'Incorrect information on your report',
        'Account status incorrect',
        'Same letter',
        'Closed with non-monetary relief',
    ),
    (
        '2023-09-02',
        'Credit reporting or other personal consumer reports',
        'Incorrect information on your report',
        'Account status incorrect',
        'Same letter',
        'Closed with non-monetary relief',
    ),
    (
        '2023-09-03',
        'Credit reporting or other personal consumer reports',
        'Improper use of your report',
        'Reporting company used your report improperly',
        'Same letter',
        'Closed with explanation',
    ),
    (
        '2026-01-05',
        'Credit card',
        'Fees or interest',
        'Unexpected increase in interest rate',
        'On XX/XX/XXXX I was charged {$25.00}.\nThen "again".',
        'Closed with monetary relief',
    ),
    (
        '2026-01-20',
        'Credit reporting or other personal consumer reports',
        'Incorrect information on your report',
        'Account status incorrect',
        'Contact me at someone@example.com',
        'Closed with explanation',
    ),
    (
        '2026-02-01',
        'Mortgage',
        'Struggling to pay mortgage',
        'Loan modification',
        '   ',
        'In progress',
    ),
]


def archive_row(i: int, row: tuple) -> dict:
    date, product, issue, sub_issue, narrative, response = row
    return {
        'Date received': date,
        'Product': product,
        'Sub-product': '',
        'Issue': issue,
        'Sub-issue': sub_issue,
        'Consumer complaint narrative': narrative,
        'Company public response': '',
        'Company': 'EXAMPLE CO',
        'State': 'TX',
        'ZIP code': '750XX',
        'Tags': '',
        'Submitted via': 'Web',
        'Date sent to company': date,
        'Company response to consumer': response,
        'Timely response?': 'Yes',
        'Complaint ID': str(1000 + i),
    }


def write_archive_zip(path: Path, rows: list[tuple], header: list[str] | None = None) -> Path:
    """Write a ZIP with one CSV shaped like the CFPB archive files."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header or list(COLUMNS), extrasaction='ignore')
    writer.writeheader()
    for i, row in enumerate(rows):
        writer.writerow(archive_row(i, row))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(path.with_suffix('.csv').name, buffer.getvalue())
    return path


@pytest.fixture
def archive_zip(tmp_path: Path) -> Path:
    raw = tmp_path / 'raw'
    raw.mkdir()
    return write_archive_zip(raw / 'CCDB_Export_test.zip', ROWS)
