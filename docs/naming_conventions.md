# Naming conventions

- Names use `snake_case`: lowercase words joined by underscores, in English.
- Avoid words that SQL reserves.

## Tables

| Layer | Pattern | Example |
|:--|:--|:--|
| Bronze | `<source>_<table>`, keeping the source's own table name | `crm_cust_info`, `erp_loc_a101` |
| Silver | Same names as Bronze | `crm_cust_info` |
| Gold | `<role>_<entity>`, in business words | `dim_customers`, `fact_sales` |

The role in Gold is `dim` for a dimension and `fact` for a fact table.

## Columns

- A surrogate key ends in `_key`, for example `customer_key`.
- A column the warehouse adds starts with `dwh_`, for example `dwh_create_date`.

## Scripts and procedures

- Scripts start with a number that gives the run order: `01_init_database.sql`, `02_ddl_bronze.sql`, and so on.
- A load procedure is named `load_<layer>` and lives in its own layer's schema: `bronze.load_bronze`, `silver.load_silver`.
