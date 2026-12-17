"""
Run the Silver and Gold logic on a laptop, without SQL Server.

What it does
- Loads the six CSV files into an in-memory DuckDB, as the Bronze layer.
- Takes the INSERT statements out of scripts/05_load_silver.sql and the views out of scripts/06_ddl_gold.sql,
  translates them from T-SQL to DuckDB with sqlglot, and runs them.
- Prints the row count of every table and view, and runs the analytics file the same way.

This is a smoke test of the SQL logic, not a replacement for SQL Server.
Run:  pip install duckdb sqlglot  &&  python tools/duckdb_smoke_test.py
"""
import re
import sys
from pathlib import Path

import duckdb
import sqlglot

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "datasets"

BRONZE = {
    "crm_cust_info": ("source_crm/cust_info.csv",
        "cst_id INT, cst_key VARCHAR, cst_firstname VARCHAR, cst_lastname VARCHAR, "
        "cst_marital_status VARCHAR, cst_gndr VARCHAR, cst_create_date DATE"),
    "crm_prd_info": ("source_crm/prd_info.csv",
        "prd_id INT, prd_key VARCHAR, prd_nm VARCHAR, prd_cost INT, prd_line VARCHAR, "
        "prd_start_dt DATE, prd_end_dt DATE"),
    "crm_sales_details": ("source_crm/sales_details.csv",
        "sls_ord_num VARCHAR, sls_prd_key VARCHAR, sls_cust_id INT, sls_order_dt INT, "
        "sls_ship_dt INT, sls_due_dt INT, sls_sales INT, sls_quantity INT, sls_price INT"),
    "erp_loc_a101": ("source_erp/LOC_A101.csv", "cid VARCHAR, cntry VARCHAR"),
    "erp_cust_az12": ("source_erp/CUST_AZ12.csv", "cid VARCHAR, bdate DATE, gen VARCHAR"),
    "erp_px_cat_g1v2": ("source_erp/PX_CAT_G1V2.csv",
        "id VARCHAR, cat VARCHAR, subcat VARCHAR, maintenance VARCHAR"),
}
SILVER_COLS = {  # silver tables take the same columns as bronze, plus cat_id on products
    "crm_prd_info": "prd_id INT, cat_id VARCHAR, prd_key VARCHAR, prd_nm VARCHAR, prd_cost INT, "
                    "prd_line VARCHAR, prd_start_dt DATE, prd_end_dt DATE",
    "crm_sales_details": "sls_ord_num VARCHAR, sls_prd_key VARCHAR, sls_cust_id INT, sls_order_dt DATE, "
                         "sls_ship_dt DATE, sls_due_dt DATE, sls_sales INT, sls_quantity INT, sls_price INT",
}


def tsql(sql: str) -> str:
    # DuckDB cannot take LEN() of a number, and T-SQL does it silently
    sql = re.sub(r"LEN\((sls_\w+_dt)\)", r"LEN(CAST(\1 AS VARCHAR))", sql)
    out = sqlglot.transpile(sql, read="tsql", write="duckdb")[0]
    # T-SQL reads '20101229' as a date, DuckDB wants a format
    return re.sub(r"CAST\(CAST\((sls_\w+_dt) AS TEXT\) AS DATE\)",
                  r"CAST(strptime(CAST(\1 AS TEXT), '%Y%m%d') AS DATE)", out)


def main() -> int:
    con = duckdb.connect()
    for s in ("bronze", "silver", "gold"):
        con.execute(f"CREATE SCHEMA {s}")

    for table, (path, cols) in BRONZE.items():
        con.execute(f"CREATE TABLE bronze.{table} ({cols})")
        con.execute(f"INSERT INTO bronze.{table} SELECT * FROM read_csv('{DATA / path}', header=true, "
                    f"columns={{{', '.join(repr(c.split()[0]) + ': ' + repr(c.split()[1]) for c in cols.split(', '))}}}, "
                    f"nullstr=['', 'NULL'], dateformat='%Y-%m-%d')")
        # silver starts as an empty twin of bronze (same columns), except where it differs
        silver_cols = SILVER_COLS.get(table, cols)
        con.execute(f"CREATE TABLE silver.{table} ({silver_cols})")

    script = (ROOT / "scripts" / "05_load_silver.sql").read_text(encoding="utf-8")
    inserts = re.findall(r"(INSERT INTO silver\.\w+\s*\(.*?\)\s*SELECT.*?)(?=\n\s*SET @end_time)", script, re.S)
    if len(inserts) != 6:
        print(f"expected 6 INSERT statements in 05_load_silver.sql, found {len(inserts)}")
        return 1
    for stmt in inserts:
        con.execute(tsql(stmt.strip().rstrip(";")))

    gold = (ROOT / "scripts" / "06_ddl_gold.sql").read_text(encoding="utf-8")
    for batch in re.split(r"^\s*GO\s*$", gold, flags=re.M):
        batch = re.sub(r"/\*.*?\*/|--[^\n]*", "", batch, flags=re.S).strip()
        if batch.startswith("CREATE VIEW"):
            con.execute(tsql(batch.rstrip(";")))

    print(f"{'layer.table':34s}rows")
    for schema in ("bronze", "silver", "gold"):
        for (name,) in con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema=? ORDER BY 1", [schema]).fetchall():
            n = con.execute(f"SELECT COUNT(*) FROM {schema}.{name}").fetchone()[0]
            print(f"{schema + '.' + name:34s}{n}")

    # Only blocks marked "Expectation: No Results" must come back empty.
    # The others list distinct values, or show a range, for a person to read.
    for name in ("quality_checks_silver.sql", "quality_checks_gold.sql"):
        text = re.sub(r"/\*.*?\*/", "", (ROOT / "tests" / name).read_text(encoding="utf-8"), flags=re.S)
        must_be_empty = failed = 0
        for block in re.split(r";\s*(?:\n|$)", text):
            sql = re.sub(r"--[^\n]*", "", block).strip()
            if not sql.upper().startswith("SELECT") or not re.search(r"Expectation:\s*No results", block, re.I):
                continue
            must_be_empty += 1
            if con.execute(tsql(sql)).fetchall():
                failed += 1
                print(f"  FAILED check in {name}: {sql[:80]!r}")
        print(f"tests/{name}: {must_be_empty} must-be-empty checks, {failed} failed")

    analytics = ROOT / "scripts" / "07_analytics.sql"
    if analytics.exists():
        text = analytics.read_text(encoding="utf-8")
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        text = re.sub(r"^\s*GO\s*$|^\s*USE\s+\w+;", "", text, flags=re.M)
        queries = [q for q in re.split(r";\s*(?:\n|$)", text) if re.sub(r"--[^\n]*", "", q).strip()]
        for i, q in enumerate(queries, 1):
            rows = con.execute(tsql(q.strip())).fetchall()
            print(f"analytics query {i}: {len(rows)} rows, first row: {rows[0] if rows else None}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
