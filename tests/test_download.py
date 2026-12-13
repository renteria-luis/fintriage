import io
from pathlib import Path

import pytest

from fintriage.data import download


def test_archive_urls_lists_21_unique_files_oldest_first() -> None:
    urls = download.archive_urls()
    assert len(urls) == 21
    assert len(set(urls)) == 21
    assert all(u.startswith('https://files.consumerfinance.gov/') for u in urls)
    assert '1_December_2011' in urls[0]
    assert '21_August_2026' in urls[-1]


def test_is_complete_compares_size(tmp_path: Path) -> None:
    path = tmp_path / 'f.zip'
    assert not download.is_complete(path, 3)
    path.write_bytes(b'abc')
    assert download.is_complete(path, 3)
    assert not download.is_complete(path, 4)


def test_download_file_writes_bytes_and_no_part_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(download.urllib.request, 'urlopen', lambda *a, **k: io.BytesIO(b'zip'))
    dest = tmp_path / 'f.zip'
    download.download_file('https://example.test/f.zip', dest)
    assert dest.read_bytes() == b'zip'
    assert not list(tmp_path.glob('*.part'))


def test_download_archive_fetches_only_missing_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fetched = []
    monkeypatch.setattr(download, 'remote_size', lambda url: 3)

    def fake_download(url: str, dest: Path) -> None:
        fetched.append(dest.name)
        dest.write_bytes(b'abc')

    monkeypatch.setattr(download, 'download_file', fake_download)
    (tmp_path / download.ARCHIVE_FILES[0]).write_bytes(b'abc')  # already complete
    paths = download.download_archive(tmp_path)
    assert len(paths) == 21
    assert len(fetched) == 20
    assert download.ARCHIVE_FILES[0] not in fetched


def test_download_archive_fails_on_size_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(download, 'remote_size', lambda url: 10)
    monkeypatch.setattr(download, 'download_file', lambda url, dest: dest.write_bytes(b'abc'))
    with pytest.raises(OSError, match='size does not match'):
        download.download_archive(tmp_path)
