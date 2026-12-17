# Data quality findings

What was wrong in the source files, and what the Silver layer does about it.

The counts below come from running the project's own logic on a local DuckDB copy of the six files (`tools/duckdb_smoke_test.py`). They are counts of rows in the files, so SQL Server gives the same numbers.

## CRM

| Finding | Rows | Fix in Silver |
|:--|--:|:--|
| Customers with no `cst_id` | 4 | Dropped. |
| `cst_id` values that appear more than once | 5 ids | Keep only the record with the latest `cst_create_date`. In total, 10 rows are removed (the 4 above and 6 repeats), so 18,494 rows become 18,484. |
| Gender stored as a one-letter code or empty | 18,494 | `F` and `M` become `Female` and `Male`. Anything else becomes `n/a`. 4,578 rows were empty. |
| Marital status stored as `S` or `M` | 18,494 | Becomes `Single` or `Married`. Empty becomes `n/a`. |
| Product cost missing | 2 | Set to `0`. |
| Product line stored as a code | 397 | `M`, `R`, `S`, `T` become `Mountain`, `Road`, `Other Sales`, `Touring`. |
| Products with several versions | 397 rows, 295 current | The end date of a version is set to the day before the next version starts. Gold keeps the current version. |
| Order dates that are `0` or not eight digits | 19 | Set to empty (`NULL`). |
| Sales amount that is missing, not positive, or not quantity times price | 23 | Recomputed as quantity times the absolute price. |
| Price that is missing or not positive | 12 | Derived as sales divided by quantity. |

After these fixes no order is dated after its shipping date or its due date.

## ERP

| Finding | Rows | Fix in Silver |
|:--|--:|:--|
| Customer ids carry a `NAS` prefix that the CRM does not have | 11,042 | The prefix is removed, so ERP and CRM join. |
| Birth dates in the future | 16 | Set to empty. |
| Gender spelled in several ways (`F`, `Female`, `M`, `Male`, empty) | 18,484 | Standardised to `Female`, `Male` or `n/a`. |
| Country stored as a code (`DE`, `US`, `USA`) or blank | 566 + 1,500 + 2,591, plus blanks | `DE` becomes `Germany`, `US` and `USA` become `United States`, blank becomes `n/a`. |
| Location ids contain a dash | all | The dash is removed, so they match the customer code. |

## Left as it is

- 15 customers have a birth date before 1924. The Silver check lists them, but the data is not changed.

## Gold

- Every one of the 60,398 fact rows finds a customer and a product, so no key is missing after the joins.
- 19 fact rows have no order date. They stay in the table, and the date reports skip them.
