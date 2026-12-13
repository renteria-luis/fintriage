"""DuckDB queries over the Parquet archive, shared by the notebooks and the public page.

Every function takes a connection from connect() and returns a DuckDB relation (a lazy
query). Call .df() for a pandas table or .fetchall() for Python tuples.
"""

from pathlib import Path

import duckdb

from fintriage.data.to_parquet import COLUMNS

# Columns that label_date_ranges() and distinct_labels() accept. A fixed list keeps
# column names out of free-form SQL strings.
LABEL_COLUMNS = ('product', 'sub_product', 'issue', 'sub_issue', 'company_response')

# Redaction and leak patterns found in the narratives (RE2 regular expressions).
PATTERNS = {
    'masked_text': r'X{2,}',
    'masked_date': r'XX/XX/(XXXX|\d{4})',
    'masked_date_year_kept': r'XX/XX/\d{4}',
    'amount': r'\{\$[\d,]+(\.\d+)?\}',
    # The local part must have a character other than X, so masked ones (XXXX@...) do not count.
    'email': r'\b[\w.+-]*[0-9A-WYZa-wyz_][\w.+-]*@[\w-]+\.[\w.]+\b',
    'phone': r'\b\d{3}[-.]\d{3}[-.]\d{4}\b',
}


def connect(processed_dir: Path, memory_limit: str = '4GB') -> duckdb.DuckDBPyConnection:
    """Open an in-memory DuckDB with a `complaints` view over every Parquet file.

    The view adds `has_narrative`: TRUE when the row has non-blank text.
    """
    con = duckdb.connect()
    con.execute(f"SET memory_limit = '{memory_limit}'")
    con.execute('SET enable_progress_bar = false')  # keeps notebook outputs clean
    con.execute(
        'CREATE VIEW complaints AS '
        "SELECT *, coalesce(trim(narrative), '') <> '' AS has_narrative "
        f"FROM read_parquet('{processed_dir}/*.parquet')"
    )
    return con


def overview(con: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyRelation:
    """Total complaints, unique IDs, complaints with a narrative and the date range."""
    return con.sql("""
        SELECT count(*) AS n_complaints,
               count(DISTINCT complaint_id) AS unique_ids,
               count(*) FILTER (WHERE has_narrative) AS narratives,
               narratives / n_complaints AS narrative_share,
               min(date_received) AS first_date,
               max(date_received) AS last_date
        FROM complaints
    """)


def empty_share(
    con: duckdb.DuckDBPyConnection, before: str | None = None
) -> duckdb.DuckDBPyRelation:
    """Share of empty values per column, optionally only for rows received before a date."""
    where = f"WHERE date_received < DATE '{before}'" if before else ''
    checks = ', '.join(
        f'avg(CASE WHEN {c} IS NULL THEN 1 ELSE 0 END) AS "{c}"' for c in COLUMNS.values()
    )
    return con.sql(f"""
        UNPIVOT (SELECT {checks} FROM complaints {where})
        ON COLUMNS(*) INTO NAME column_name VALUE empty_share
    """)


def narrative_date_range(con: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyRelation:
    """First and last date with a narrative, and how many narratives Aug 2026 has."""
    return con.sql("""
        SELECT min(date_received) AS first_narrative,
               max(date_received) AS last_narrative,
               count(*) FILTER (WHERE date_received >= DATE '2026-08-01') AS narratives_aug_2026
        FROM complaints
        WHERE has_narrative
    """)


def narrative_share_by_year(con: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyRelation:
    """Share of complaints that have a narrative, per year.

    TODO(Luis): write this query. Return one row per year, oldest first, with columns
    year, n_complaints, narratives, narrative_share (a number from 0 to 1).

    Hints:
    - Query the `complaints` view; `has_narrative` is TRUE when a row has text.
    - year(date_received) gives the year of a date.
    - count(*) FILTER (WHERE ...) counts only the rows that pass the condition
      (overview() uses it).
    - DuckDB lets you reuse a column name later in the same SELECT, but never name a
      column `complaints`: that is the view's name, and DuckDB would read the whole row.
    - When it works, remove the skip line above test_narrative_share_by_year in
      tests/test_queries.py and run: uv run pytest tests/test_queries.py
    """
    raise NotImplementedError('TODO(Luis): see the docstring of narrative_share_by_year')


def outcome_shares_by_year(con: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyRelation:
    """How companies closed complaints with a narrative: share of each outcome per year."""
    return con.sql("""
        WITH counts AS (
            SELECT year(date_received) AS year, company_response, count(*) AS n
            FROM complaints
            WHERE has_narrative
            GROUP BY ALL
        )
        SELECT *, n / sum(n) OVER (PARTITION BY year) AS share
        FROM counts
        ORDER BY year, n DESC
    """)


def label_date_ranges(
    con: duckdb.DuckDBPyConnection,
    column: str = 'product',
    start: str = '1900-01-01',
    end: str = '2100-01-01',
) -> duckdb.DuckDBPyRelation:
    """Each label of a column with its row count and the first and last date it appears,
    among rows received in [start, end)."""
    if column not in LABEL_COLUMNS:
        raise ValueError(f'column must be one of {LABEL_COLUMNS}')
    return con.sql(
        f"""
        SELECT {column} AS label,
               count(*) AS n,
               min(date_received) AS first_date,
               max(date_received) AS last_date
        FROM complaints
        WHERE date_received >= CAST($start AS DATE) AND date_received < CAST($end AS DATE)
        GROUP BY ALL
        ORDER BY first_date, label
        """,
        params={'start': start, 'end': end},
    )


def label_counts_by_month(
    con: duckdb.DuckDBPyConnection, column: str = 'product'
) -> duckdb.DuckDBPyRelation:
    """Rows per label and month (first day of the month). Shows when labels start,
    stop or pause."""
    if column not in LABEL_COLUMNS:
        raise ValueError(f'column must be one of {LABEL_COLUMNS}')
    return con.sql(f"""
        SELECT CAST(date_trunc('month', date_received) AS DATE) AS month,
               {column} AS label,
               count(*) AS n
        FROM complaints
        GROUP BY ALL
        ORDER BY month, label
    """)


def distinct_labels(con: duckdb.DuckDBPyConnection, column: str, start: str, end: str) -> int:
    """Number of distinct labels of a column among rows received in [start, end)."""
    if column not in LABEL_COLUMNS:
        raise ValueError(f'column must be one of {LABEL_COLUMNS}')
    row = con.execute(
        f'SELECT count(DISTINCT {column}) FROM complaints '
        'WHERE date_received >= CAST(? AS DATE) AND date_received < CAST(? AS DATE)',
        [start, end],
    ).fetchall()[0]
    return row[0]


def stable_period_start(con: duckdb.DuckDBPyConnection, current_since: str) -> str:
    """First date after the last product rename.

    A product label is current if it appears on or after current_since. The stable
    period starts the day after the last row with any other (retired) label.
    """
    row = con.execute(
        """
        WITH current_labels AS (
            SELECT DISTINCT product FROM complaints
            WHERE date_received >= CAST(? AS DATE)
        )
        SELECT max(date_received) + 1 FROM complaints
        WHERE product NOT IN (SELECT product FROM current_labels)
        """,
        [current_since],
    ).fetchall()[0]
    return row[0].isoformat()


def product_mix(con: duckdb.DuckDBPyConnection, years: list[int]) -> duckdb.DuckDBPyRelation:
    """Complaints with a narrative per product in the given years, with the share per year."""
    return con.sql(
        """
        WITH counts AS (
            SELECT year(date_received) AS year, product, count(*) AS narratives
            FROM complaints
            WHERE has_narrative AND list_contains(?, year(date_received))
            GROUP BY ALL
        )
        SELECT *, narratives / sum(narratives) OVER (PARTITION BY year) AS share
        FROM counts
        ORDER BY year, narratives DESC
        """,
        params=[years],
    )


def duplicate_share_between(
    con: duckdb.DuckDBPyConnection, start: str, end: str
) -> duckdb.DuckDBPyRelation:
    """Narratives received in [start, end) whose exact text repeats an earlier row
    of the same window."""
    return con.sql(
        """
        SELECT count(*) AS narratives,
               count(DISTINCT narrative) AS unique_narratives,
               1 - unique_narratives / narratives AS duplicate_share
        FROM complaints
        WHERE has_narrative
          AND date_received >= CAST($start AS DATE)
          AND date_received < CAST($end AS DATE)
        """,
        params={'start': start, 'end': end},
    )


def duplicate_share_by_month(con: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyRelation:
    """Share of narratives per month whose exact text repeats another one of that month.

    TODO(Luis): write this query. Return one row per month, oldest first, with columns
    month (first day of the month, as a DATE), narratives, unique_narratives,
    duplicate_share (a number from 0 to 1).

    Hints:
    - Start from duplicate_share_between(): it does the same for one date window.
      Here you want one result per month instead of one for a window.
    - date_trunc('month', date_received) gives the first day of the month, but as a
      timestamp (date + time): wrap it in CAST(... AS DATE).
    - Only rows with a narrative count.
    - When it works, remove the skip line above test_duplicate_share_by_month in
      tests/test_queries.py and run: uv run pytest tests/test_queries.py
    """
    raise NotImplementedError('TODO(Luis): see the docstring of duplicate_share_by_month')


def redaction_counts(con: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyRelation:
    """How many narratives match each pattern in PATTERNS, and the share of all narratives."""
    counts = ', '.join(
        f"count(*) FILTER (WHERE regexp_matches(narrative, '{p}')) AS {name}"
        for name, p in PATTERNS.items()
    )
    return con.sql(f"""
        UNPIVOT (SELECT count(*) AS narratives, {counts} FROM complaints WHERE has_narrative)
        ON COLUMNS(* EXCLUDE (narratives)) INTO NAME pattern VALUE n
    """).select('pattern, n, n / narratives AS share')


def redaction_examples(
    con: duckdb.DuckDBPyConnection, pattern: str, n: int = 2, seed: int = 42
) -> list[str]:
    """A few short text windows (about 40 characters each side) around a pattern match.

    Only windows are returned, never whole narratives, and only for redaction patterns.
    """
    if pattern not in ('masked_text', 'masked_date', 'masked_date_year_kept', 'amount'):
        raise ValueError('examples are allowed only for redaction patterns, never for leaks')
    regex = PATTERNS[pattern]
    rows = con.execute(
        f"""
        SELECT regexp_extract(narrative, '.{{0,40}}{regex}.{{0,40}}') AS snippet
        FROM complaints
        WHERE has_narrative AND regexp_matches(narrative, '{regex}')
        ORDER BY hash(complaint_id, ?)
        LIMIT ?
        """,
        [seed, n],
    ).fetchall()
    return [r[0].replace('\n', ' ') for r in rows]
