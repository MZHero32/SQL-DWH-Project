# SQL Data Warehouse Project

[![Built with Data With Baraa](https://img.shields.io/badge/Built_with-Data_With_Baraa-F5B301?style=for-the-badge)](https://github.com/DataWithBaraa/sql-data-warehouse-project)

A data warehouse built in SQL Server from two source systems, a CRM and an ERP. Raw CSV files go in. A cleaned, star-schema model for analytics comes out.

I built it by following the free *Data With Baraa* SQL data warehouse project, and then reorganised it and added my own parts. The full list of what is mine is in [What I changed](#what-i-changed).

## Architecture

The warehouse follows the medallion pattern: three layers, each one cleaner than the one before.

```mermaid
flowchart LR
    subgraph Sources
        CRM[CRM<br/>3 CSV files]
        ERP[ERP<br/>3 CSV files]
    end
    subgraph SQL["SQL Server"]
        B[Bronze<br/>raw tables]
        S[Silver<br/>cleaned tables]
        G[Gold<br/>star schema views]
    end
    CRM --> B
    ERP --> B
    B -->|bronze.load_bronze| S
    S -->|silver.load_silver| G
    G --> R[Analytics queries]
```

| Layer | What it holds | How it is built |
|:--|:--|:--|
| Bronze | The six files exactly as they arrive | `BULK INSERT`, in `bronze.load_bronze` |
| Silver | The same data, cleaned and standardised | Stored procedure `silver.load_silver` |
| Gold | One fact view and two dimension views | Views over Silver |

## Data model

```mermaid
erDiagram
    dim_customers ||--o{ fact_sales : places
    dim_products  ||--o{ fact_sales : sold_in
    dim_customers {
        int customer_key PK
        int customer_id
        string customer_number
        string first_name
        string last_name
        string country
        string marital_status
        string gender
        date birthdate
        date create_date
    }
    dim_products {
        int product_key PK
        int product_id
        string product_number
        string product_name
        string category
        string subcategory
        string product_line
        int cost
        date start_date
    }
    fact_sales {
        string order_number
        int product_key FK
        int customer_key FK
        date order_date
        date shipping_date
        date due_date
        int sales_amount
        int quantity
        int price
    }
```

Every column is described in the [data catalog](docs/data_catalog.md).

## Repository layout

```
datasets/            the six source files
  source_crm/        cust_info, prd_info, sales_details
  source_erp/        CUST_AZ12, LOC_A101, PX_CAT_G1V2
scripts/             SQL Server scripts, numbered in the order to run them
tests/               quality checks for Silver and Gold
tools/               a local smoke test that needs no SQL Server
docs/                data catalog, naming rules, data quality findings
```

## How to run it

You need SQL Server (Express is enough) and SSMS or Azure Data Studio.

| Step | Script | What it does |
|--:|:--|:--|
| 1 | `scripts/01_init_database.sql` | Creates the `datawarehouse` database and the three schemas |
| 2 | `scripts/02_ddl_bronze.sql` | Creates the Bronze tables |
| 3 | `scripts/03_load_bronze.sql` | Creates the Bronze load procedure. Then run `EXEC bronze.load_bronze;` |
| 4 | `scripts/04_ddl_silver.sql` | Creates the Silver tables |
| 5 | `scripts/05_load_silver.sql` | Creates the Silver load procedure. Then run `EXEC silver.load_silver;` |
| 6 | `scripts/06_ddl_gold.sql` | Creates the Gold views |
| 7 | `tests/quality_checks_silver.sql`, `tests/quality_checks_gold.sql` | Checks the result |
| 8 | `scripts/07_analytics.sql` | Runs the reports |

Before step 3, open `scripts/03_load_bronze.sql` and change the six `BULK INSERT` paths to the folder where this repository's `datasets` folder is on your machine. SQL Server must be able to read that folder.

### Try the logic without SQL Server

```
pip install duckdb sqlglot
python tools/duckdb_smoke_test.py
```

The script loads the six files into DuckDB, translates the Silver and Gold SQL from T-SQL, runs it, runs the checks marked "No Results", and runs the analytics queries. It prints a row count for every table and view. It is a quick check of the logic. SQL Server is still the real target.

## Results

Silver and Gold on the full data set:

| Table or view | Rows |
|:--|--:|
| silver.crm_cust_info | 18,484 (from 18,494 in Bronze) |
| silver.crm_prd_info | 397 |
| silver.crm_sales_details | 60,398 |
| gold.dim_customers | 18,484 |
| gold.dim_products | 295 (current products only) |
| gold.fact_sales | 60,398 |

What was wrong in the raw files and how each problem is fixed is in [data quality findings](docs/data_quality_findings.md).

## What I changed

The project is based on the MIT-licensed work of Baraa Khatib Salkini. These parts are mine:

- A different layout: numbered scripts in the order they run, a `datasets` folder, and separate `tests`, `tools` and `docs` folders.
- A new header for every script, written as a short summary of what the script does and how to run it.
- `scripts/07_analytics.sql`: six reports of my own. They cover monthly revenue with month-over-month change and a running total, revenue by category, revenue by country, the top ten customers, four spending groups with `NTILE`, and shipping time and late-shipment rate by year.
- `tools/duckdb_smoke_test.py`: runs the Silver and Gold logic, the checks and the reports on a laptop without SQL Server.
- `docs/data_quality_findings.md`: counts of the problems found in the files, measured by me, and the fix for each.
- The data catalog and naming rules, rewritten, and the Mermaid diagrams in this file.

The cleaning rules in `05_load_silver.sql` and the Gold views follow the original project.

## Credits and license

Original project: [DataWithBaraa/sql-data-warehouse-project](https://github.com/DataWithBaraa/sql-data-warehouse-project) by Baraa Khatib Salkini, released under the MIT license. The datasets come from that project.

This repository is released under the [MIT License](LICENSE). It keeps the original copyright notice, as the license requires.
