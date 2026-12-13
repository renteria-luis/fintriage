import zipfile
from datetime import date
from pathlib import Path

import duckdb
import pytest
from conftest import ROWS, write_archive_zip

from fintriage.data import to_parquet
from fintriage.data.to_parquet import COLUMNS


def test_read_header_returns_the_16_columns(archive_zip: Path) -> None:
    assert to_parquet.read_header(archive_zip) == list(COLUMNS)


def test_check_header_rejects_changed_columns() -> None:
    with pytest.raises(ValueError, match='unexpected columns'):
        to_parquet.check_header(['Date received', 'Product'], 'x.zip')


def test_csv_member_requires_exactly_one_csv(tmp_path: Path) -> None:
    path = tmp_path / 'two.zip'
    with zipfile.ZipFile(path, 'w') as zf:
        zf.writestr('a.csv', 'x')
        zf.writestr('b.csv', 'y')
    with pytest.raises(ValueError, match='expected one CSV'):
        to_parquet.csv_member(path)


def test_zip_summary_reports_sizes_and_header(archive_zip: Path) -> None:
    summary = to_parquet.zip_summary(archive_zip)
    assert summary['file'] == 'CCDB_Export_test.zip'
    assert summary['header'] == list(COLUMNS)
    assert summary['zip_mb'] >= 0


def test_convert_zip_keeps_rows_types_and_text(archive_zip: Path, tmp_path: Path) -> None:
    out = to_parquet.convert_zip(archive_zip, tmp_path / 'out', duckdb.connect())
    rel = duckdb.sql(f"SELECT * FROM '{out}' ORDER BY complaint_id")
    rows = rel.fetchall()
    cols = rel.columns
    assert len(rows) == len(ROWS)
    assert cols[:16] == list(COLUMNS.values())
    assert cols[16] == 'source_file'
    first = dict(zip(cols, rows[0], strict=True))
    assert first['date_received'] == date(2015, 3, 10)
    assert first['complaint_id'] == 1000
    assert first['sub_issue'] is None  # empty strings become NULL
    assert first['source_file'] == 'CCDB_Export_test.zip'
    narrative = dict(zip(cols, rows[6], strict=True))['narrative']
    assert narrative == 'On XX/XX/XXXX I was charged {$25.00}.\nThen "again".'


def test_convert_zip_rejects_unexpected_header(tmp_path: Path) -> None:
    bad = write_archive_zip(tmp_path / 'bad.zip', ROWS, header=['Date received', 'Product'])
    with pytest.raises(ValueError, match='unexpected columns'):
        to_parquet.convert_zip(bad, tmp_path / 'out', duckdb.connect())


def test_convert_all_skips_up_to_date_files(archive_zip: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / 'out'
    first = to_parquet.convert_all(archive_zip.parent, out_dir)
    mtime = first[0].stat().st_mtime_ns
    second = to_parquet.convert_all(archive_zip.parent, out_dir)
    assert second == first
    assert second[0].stat().st_mtime_ns == mtime
    assert not list(out_dir.glob('*.part'))


def test_convert_all_fails_without_zips(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        to_parquet.convert_all(tmp_path, tmp_path / 'out')
