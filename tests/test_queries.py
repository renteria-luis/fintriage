from datetime import date
from pathlib import Path

import duckdb
import pytest

from fintriage.data import queries, to_parquet


@pytest.fixture
def con(archive_zip: Path, tmp_path: Path) -> duckdb.DuckDBPyConnection:
    out_dir = tmp_path / 'processed'
    to_parquet.convert_all(archive_zip.parent, out_dir)
    return queries.connect(out_dir, memory_limit='1GB')


def test_overview(con: duckdb.DuckDBPyConnection) -> None:
    complaints, unique_ids, narratives, share, first, last = queries.overview(con).fetchall()[0]
    assert (complaints, unique_ids, narratives) == (9, 9, 6)  # a blank narrative is not one
    assert share == pytest.approx(6 / 9)
    assert (first, last) == (date(2015, 3, 10), date(2026, 2, 1))


def test_empty_share_overall_and_before_a_date(con: duckdb.DuckDBPyConnection) -> None:
    overall = dict(queries.empty_share(con).fetchall())
    assert overall['sub_issue'] == pytest.approx(3 / 9)
    assert overall['narrative'] == pytest.approx(2 / 9)
    assert overall['complaint_id'] == 0
    early = dict(queries.empty_share(con, before='2018-05-01').fetchall())
    assert early['sub_issue'] == 1


def test_narrative_date_range(con: duckdb.DuckDBPyConnection) -> None:
    first, last, aug_2026 = queries.narrative_date_range(con).fetchall()[0]
    assert (first, last, aug_2026) == (date(2015, 3, 10), date(2026, 1, 20), 0)


def test_outcome_shares_by_year(con: duckdb.DuckDBPyConnection) -> None:
    rows = [r for r in queries.outcome_shares_by_year(con).fetchall() if r[0] == 2023]
    assert rows[0][1:3] == ('Closed with non-monetary relief', 2)
    assert rows[0][3] == pytest.approx(2 / 3)


def test_label_date_ranges(con: duckdb.DuckDBPyConnection) -> None:
    rows = queries.label_date_ranges(con, 'product').fetchall()
    assert rows[0] == ('Credit reporting', 2, date(2015, 3, 10), date(2017, 4, 22))
    with pytest.raises(ValueError):
        queries.label_date_ranges(con, 'company')
    window = queries.label_date_ranges(con, 'product', '2023-08-01', '2023-10-01').fetchall()
    assert [r[0] for r in window] == [
        'Credit reporting, credit repair services, or other personal consumer reports',
        'Credit reporting or other personal consumer reports',
    ]


def test_label_counts_by_month(con: duckdb.DuckDBPyConnection) -> None:
    rows = queries.label_counts_by_month(con, 'product').fetchall()
    assert rows[0] == (date(2015, 3, 1), 'Credit reporting', 1)
    assert sum(r[2] for r in rows) == 9
    with pytest.raises(ValueError):
        queries.label_counts_by_month(con, 'narrative')


def test_distinct_labels(con: duckdb.DuckDBPyConnection) -> None:
    assert queries.distinct_labels(con, 'issue', '2023-01-01', '2024-01-01') == 2


def test_stable_period_start_is_day_after_last_retired_label(
    con: duckdb.DuckDBPyConnection,
) -> None:
    assert queries.stable_period_start(con, current_since='2026-01-01') == '2023-08-26'


def test_product_mix(con: duckdb.DuckDBPyConnection) -> None:
    rows = queries.product_mix(con, [2026]).fetchall()
    assert {r[1] for r in rows} == {
        'Credit card',
        'Credit reporting or other personal consumer reports',
    }
    assert all(r[3] == pytest.approx(0.5) for r in rows)


def test_duplicate_share_between(con: duckdb.DuckDBPyConnection) -> None:
    narratives, unique, share = queries.duplicate_share_between(
        con, '2023-08-01', '2023-10-01'
    ).fetchall()[0]
    assert (narratives, unique) == (3, 1)
    assert share == pytest.approx(2 / 3)


def test_redaction_counts(con: duckdb.DuckDBPyConnection) -> None:
    counts = {p: n for p, n, _ in queries.redaction_counts(con).fetchall()}
    assert counts == {
        'masked_text': 2,
        'masked_date': 1,
        'masked_date_year_kept': 0,
        'amount': 1,
        'email': 1,
        'phone': 0,
    }


def test_redaction_examples_returns_short_windows_only(con: duckdb.DuckDBPyConnection) -> None:
    snippets = queries.redaction_examples(con, 'amount')
    assert len(snippets) == 1
    assert '{$25.00}' in snippets[0]
    assert '\n' not in snippets[0]
    with pytest.raises(ValueError):
        queries.redaction_examples(con, 'email')


@pytest.mark.skip(reason='TODO(Luis): write narrative_share_by_year in queries.py')
def test_narrative_share_by_year(con: duckdb.DuckDBPyConnection) -> None:
    rows = queries.narrative_share_by_year(con).fetchall()
    assert [r[:3] for r in rows] == [(2015, 2, 1), (2017, 1, 0), (2023, 3, 3), (2026, 3, 2)]
    assert [r[3] for r in rows] == pytest.approx([0.5, 0.0, 1.0, 2 / 3])


@pytest.mark.skip(reason='TODO(Luis): write duplicate_share_by_month in queries.py')
def test_duplicate_share_by_month(con: duckdb.DuckDBPyConnection) -> None:
    rows = queries.duplicate_share_by_month(con).fetchall()
    assert [r[:3] for r in rows] == [
        (date(2015, 3, 1), 1, 1),
        (date(2023, 8, 1), 1, 1),
        (date(2023, 9, 1), 2, 1),
        (date(2026, 1, 1), 2, 2),
    ]
    assert [r[3] for r in rows] == pytest.approx([0.0, 0.0, 0.5, 0.0])
