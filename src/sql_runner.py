"""Execute SQL analytics scripts in `sql/` using DuckDB."""

from __future__ import annotations

from pathlib import Path
import re

import duckdb
import pandas as pd

from src.config import (
    DATA_QUALITY_LOG_CSV,
    RENT_PANEL_CSV,
    RENT_UNIQUE_CSV,
    SALE_PANEL_CSV,
    SALE_UNIQUE_CSV,
    SQL_DIR,
    SQL_OUTPUTS_DIR,
)


def create_duckdb_connection(db_path: str | Path = ":memory:") -> duckdb.DuckDBPyConnection:
    """Create a DuckDB connection and register processed Kraków CSV tables."""
    con = duckdb.connect(str(db_path))
    table_map = {
        "sale_panel": SALE_PANEL_CSV,
        "sale_unique": SALE_UNIQUE_CSV,
        "rent_panel": RENT_PANEL_CSV,
        "rent_unique": RENT_UNIQUE_CSV,
        "data_quality_log": DATA_QUALITY_LOG_CSV,
    }
    for name, path in table_map.items():
        if not path.exists():
            raise FileNotFoundError(
                f"Processed table {path} missing. Run `python -m src.data_pipeline` first."
            )
        sql_path = path.resolve().as_posix()
        con.execute(
            f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM read_csv_auto('{sql_path}', header=true)"
        )
    return con


def split_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split a `.sql` file annotated with `-- query: <name>` headers into (name, sql) pairs."""
    pattern = re.compile(r"^--\s*query:\s*([a-zA-Z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    if not matches:
        return [("result", sql_text.strip())]
    queries: list[tuple[str, str]] = []
    for idx, match in enumerate(matches):
        name = match.group(1)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(sql_text)
        body = sql_text[start:end].strip().rstrip(";").strip()
        if body:
            queries.append((name, body))
    return queries


def run_all_sql(export_csv: bool = True) -> dict[str, pd.DataFrame]:
    """Run every `.sql` file under `sql/` and optionally export query outputs to CSV."""
    con = create_duckdb_connection(":memory:")
    results: dict[str, pd.DataFrame] = {}
    if export_csv:
        SQL_OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    try:
        for sql_file in sorted(SQL_DIR.glob("*.sql")):
            text = sql_file.read_text(encoding="utf-8")
            named = split_named_queries(text)
            for qname, qsql in named:
                key = f"{sql_file.stem}__{qname}" if len(named) > 1 else sql_file.stem
                df = con.execute(qsql).df()
                results[key] = df
                if export_csv:
                    df.to_csv(SQL_OUTPUTS_DIR / f"{key}.csv", index=False, encoding="utf-8")
    finally:
        con.close()

    return results


if __name__ == "__main__":
    res = run_all_sql(export_csv=True)
    for k, df in res.items():
        print(f"Executed {k}: {df.shape[0]} rows x {df.shape[1]} cols")
