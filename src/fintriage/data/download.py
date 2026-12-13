"""Download the CFPB narratives archive (21 ZIP files, about 1.4 GB) to a local folder.

The file list comes from the archive page (docs/roadmap.md, Data). It is fixed: the CFPB
stopped publishing new narratives in Aug 2026, so no new files will appear.
"""

import argparse
import shutil
import urllib.request
from pathlib import Path

BASE_URL = 'https://files.consumerfinance.gov/f/documents/'

# Oldest first. Names copied from the archive page on 2026-12-13.
ARCHIVE_FILES = (
    'CCDB_Export_1_December_2011_through_April_2018.zip',
    'CCDB_Export_2_May_2018_through_April_2021.zip',
    'CCDB_Export_3_May_2021_through_October_2022.zip',
    'CCDB_Export_4_November_2022_through_August_2023.zip',
    'CCDB_Export_5_September_2023_through_March_2024.zip',
    'CCDB_Export_6_April_2024_through_July_2024.zip',
    'CCDB_Export_7_August_2024_through_October_2024.zip',
    'CCDB_Export_8_November_2024_through_December_2024.zip',
    'CCDB_Export_9_January_2025_through_February_2025.zip',
    'CCDB_Export_10_March_2025_through_April_2025.zip',
    'CCDB_Export_11_May_2025_through_June_2025.zip',
    'CCDB_Export_12_July_2025_through_August_2025.zip',
    'CCDB_Export_13_September_2025_through_October_2025.zip',
    'CCDB_Export_14_November_2025_through_December_2025.zip',
    'CCDB_Export_15_January_2026_through_February_2026.zip',
    'CCDB_Export_16_March_2026.zip',
    'CCDB_Export_17_April_2026.zip',
    'CCDB_Export_18_May_2026.zip',
    'CCDB_Export_19_June_2026.zip',
    'CCDB_Export_20_July_2026.zip',
    'CCDB_Export_21_August_2026.zip',
)

CHUNK_BYTES = 1024 * 1024


def archive_urls() -> list[str]:
    """Return the download URL of every archive file, oldest first."""
    return [BASE_URL + name for name in ARCHIVE_FILES]


def remote_size(url: str) -> int:
    """Return the size in bytes the server reports for a file (HEAD request)."""
    request = urllib.request.Request(url, method='HEAD')
    with urllib.request.urlopen(request, timeout=60) as response:
        return int(response.headers['Content-Length'])


def is_complete(path: Path, expected_size: int) -> bool:
    """A local file counts as downloaded only if its size matches the server's."""
    return path.exists() and path.stat().st_size == expected_size


def download_file(url: str, dest: Path) -> None:
    """Stream a file to disk. Writes to a .part file first, so a cut download never
    looks complete."""
    part = dest.with_name(dest.name + '.part')
    with urllib.request.urlopen(url, timeout=60) as response, part.open('wb') as out:
        shutil.copyfileobj(response, out, CHUNK_BYTES)
    part.replace(dest)


def download_archive(dest_dir: Path) -> list[Path]:
    """Download every archive file that is missing or incomplete in dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for url in archive_urls():
        path = dest_dir / url.rsplit('/', 1)[1]
        size = remote_size(url)
        if is_complete(path, size):
            print(f'ok      {path.name}')
        else:
            print(f'fetch   {path.name} ({size / 1e6:.1f} MB)')
            download_file(url, path)
            if not is_complete(path, size):
                raise OSError(f'{path.name}: size does not match the server ({size} bytes)')
        paths.append(path)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--dest', type=Path, default=Path('data/raw'))
    args = parser.parse_args()
    download_archive(args.dest)


if __name__ == '__main__':
    main()
