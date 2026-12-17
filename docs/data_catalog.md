# Data catalog (Gold layer)

The Gold layer is a star schema made of three views. Every column below is a column of one of those views.

## gold.dim_customers

One row per customer. It joins the CRM customer record with the ERP birth date, gender and country.

| Column | Type | Meaning |
|:--|:--|:--|
| customer_key | INT | Surrogate key, made with `ROW_NUMBER()`. Fact rows join on it. |
| customer_id | INT | Customer id from the CRM. |
| customer_number | NVARCHAR(50) | Customer code that links the CRM to the ERP tables, such as `AW00011000`. |
| first_name | NVARCHAR(50) | First name, trimmed. |
| last_name | NVARCHAR(50) | Last name, trimmed. |
| country | NVARCHAR(50) | Country from the ERP location table. `n/a` when it is missing. |
| marital_status | NVARCHAR(50) | `Single`, `Married` or `n/a`. |
| gender | NVARCHAR(50) | `Male`, `Female` or `n/a`. The CRM value is used first, and the ERP value fills the gaps. |
| birthdate | DATE | Birth date from the ERP. Empty when the source value was in the future. |
| create_date | DATE | Date the customer was created in the CRM. |

## gold.dim_products

One row per current product. Older versions of a product (those with an end date) are left out.

| Column | Type | Meaning |
|:--|:--|:--|
| product_key | INT | Surrogate key, made with `ROW_NUMBER()`. |
| product_id | INT | Product id from the CRM. |
| product_number | NVARCHAR(50) | Product code used to join to the sales rows. |
| product_name | NVARCHAR(50) | Product name. |
| category_id | NVARCHAR(50) | Category code, taken from the first part of the CRM product key. |
| category | NVARCHAR(50) | Category from the ERP, such as `Bikes`. |
| subcategory | NVARCHAR(50) | Subcategory from the ERP, such as `Road Bikes`. |
| maintenance | NVARCHAR(50) | `Yes` or `No`: whether the product needs maintenance. |
| cost | INT | Product cost. `0` when the source had none. |
| product_line | NVARCHAR(50) | `Mountain`, `Road`, `Touring`, `Other Sales` or `n/a`. |
| start_date | DATE | Date this version of the product became current. |

## gold.fact_sales

One row per order line.

| Column | Type | Meaning |
|:--|:--|:--|
| order_number | NVARCHAR(50) | Order code, such as `SO43697`. |
| product_key | INT | Joins to `gold.dim_products`. |
| customer_key | INT | Joins to `gold.dim_customers`. |
| order_date | DATE | Date of the order. Empty when the source date was invalid. |
| shipping_date | DATE | Date the order shipped. |
| due_date | DATE | Date the payment was due. |
| sales_amount | INT | Value of the line: quantity times price. |
| quantity | INT | Units sold. |
| price | INT | Price of one unit. |
