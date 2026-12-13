"""Convert the raw CFPB ZIP files to Parquet, once.

Each ZIP holds one CSV. The CSV is extracted to a temporary folder (DuckDB cannot read
inside a ZIP), converted to one Parquet file with snake_case columns, and deleted.
Parquet is columnar and compressed, so later queries read only the columns they need.
"""

import argparse
import csv
import io
import tempfile
import zipfile
from pathlib import Path

import duckdb

# Original CSV header (identical in all 21 files) -> column name used in Parquet and SQL.
COLUMNS = {
    'Date received': 'date_received',
    'Product': 'product',
    'Sub-product': 'sub_product',
    'Issue': 'issue',
    'Sub-issue': 'sub_issue',
    'Consumer complaint narrative': 'narrative',
    'Company public response': 'company_public_response',
    'Company': 'company',
    'State': 'state',
    'ZIP code': 'zip_code',
    'Tags': 'tags',
    'Submitted via': 'submitted_via',
    'Date sent to company': 'date_sent_to_company',
    'Company response to consumer': 'company_response',
    'Timely response?': 'timely_response',
    'Complaint ID': 'complaint_id',
}

DATE_COLUMNS = {'date_received', 'date_sent_to_company'}


def csv_member(zip_path: Path) -> str:
    """Return the name of the single CSV inside an archive ZIP."""
    with zipfile.ZipFile(zip_path) as zf:
        names = [n for n in zf.namelist() if n.lower().endswith('.csv')]
    if len(names) != 1:
        raise ValueError(f'{zip_path.name}: expected one CSV, found {names}')
    return names[0]


def read_header(zip_path: Path) -> list[str]:
    """Read only the header row of the CSV inside a ZIP."""
    with zipfile.ZipFile(zip_path) as zf, zf.open(csv_member(zip_path)) as fh:
        return next(csv.reader(io.TextIOWrapper(fh, encoding='utf-8', newline='')))


def zip_summary(zip_path: Path) -> dict:
    """Size, CSV name and header of one archive file, for the inspection notebook."""
    member = csv_member(zip_path)
    with zipfile.ZipFile(zip_path) as zf:
        csv_bytes = zf.getinfo(member).file_size
    return {
        'file': zip_path.name,
        'zip_mb': round(zip_path.stat().st_size / 1e6, 1),
        'csv_mb': round(csv_bytes / 1e6, 1),
        'header': read_header(zip_path),
    }


def check_header(header: list[str], source: str) -> None:
    """Fail loudly if the CFPB changed the columns: loaders are written for these 16."""
    if header != list(COLUMNS):
        raise ValueError(f'{source}: unexpected columns {header}')


def select_sql(csv_path: Path, source_file: str) -> str:
    """SQL that reads one CSV, renames columns, types dates and IDs, and turns '' into NULL."""
    parts = []
    for original, name in COLUMNS.items():
        value = f'nullif("{original}", \'\')'
        if name in DATE_COLUMNS:
            value = f'CAST({value} AS DATE)'
        elif name == 'complaint_id':
            value = f'CAST({value} AS BIGINT)'
        parts.append(f'{value} AS {name}')
    parts.append(f"'{source_file}' AS source_file")
    # parallel = false: narratives contain line breaks inside quotes, and the parallel
    # reader can split a row in the middle of one (seen in the 2011-2018 file).
    return (
        f'SELECT {", ".join(parts)} '
        f"FROM read_csv('{csv_path}', header = true, all_varchar = true, "
        "quote = '\"', escape = '\"', parallel = false, strict_mode = true)"
    )


def convert_zip(zip_path: Path, out_dir: Path, con: duckdb.DuckDBPyConnection) -> Path:
    """Convert one archive ZIP to one Parquet file. Returns the Parquet path."""
    check_header(read_header(zip_path), zip_path.name)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f'{zip_path.stem}.parquet'
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(zip_path) as zf:
        csv_path = Path(zf.extract(csv_member(zip_path), tmp))
        part = out.with_name(out.name + '.part')
        con.execute(
            f"COPY ({select_sql(csv_path, zip_path.name)}) TO '{part}' "
            '(FORMAT parquet, COMPRESSION zstd)'
        )
        part.replace(out)
    return out


def is_up_to_date(zip_path: Path, out_dir: Path) -> bool:
    """Skip a ZIP whose Parquet file already exists and is newer than the ZIP."""
    out = out_dir / f'{zip_path.stem}.parquet'
    return out.exists() and out.stat().st_mtime >= zip_path.stat().st_mtime


def convert_all(src_dir: Path, out_dir: Path, force: bool = False) -> list[Path]:
    """Convert every ZIP in src_dir that has no up-to-date Parquet file."""
    zips = sorted(src_dir.glob('*.zip'))
    if not zips:
        raise FileNotFoundError(f'no ZIP files in {src_dir}; run the download first')
    con = duckdb.connect()
    outs = []
    for zip_path in zips:
        if not force and is_up_to_date(zip_path, out_dir):
            print(f'ok      {zip_path.stem}')
            outs.append(out_dir / f'{zip_path.stem}.parquet')
            continue
        print(f'convert {zip_path.stem}')
        outs.append(convert_zip(zip_path, out_dir, con))
    return outs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--src', type=Path, default=Path('data/raw'))
    parser.add_argument('--dest', type=Path, default=Path('data/processed/complaints'))
    parser.add_argument('--force', action='store_true', help='convert even if up to date')
    args = parser.parse_args()
    convert_all(args.src, args.dest, args.force)


if __name__ == '__main__':
    main()
