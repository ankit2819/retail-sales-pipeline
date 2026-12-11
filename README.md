# Retail Sales ETL Pipeline

A small, dependency-free Python ETL project that reads retail sales from CSV,
validates and transforms each row, and loads a SQLite star schema.

## Project structure

```text
retail_sales_etl.py       Command-line entry point and ETL orchestration
retail_sales/
  extract.py              CSV input and required-column checks
  transform.py            Type conversion and sales data validation
  models.py               Typed Sale record
  load.py                 SQLite warehouse loading
  sql/schema.sql          Warehouse table definitions
tests/
  test_retail_sales_etl.py Pipeline tests
data/
  sample_sales.csv        Example input
```

The stages run in order: extract CSV rows, transform them into validated
`Sale` records, then load the warehouse tables.

## Run

From this directory, using Python 3.10 or newer:

```bash
python retail_sales_etl.py --input data/sample_sales.csv --database data/retail_sales.db
```

The database is created if it does not exist. Each successful run performs an
atomic full refresh of the warehouse tables, so rerunning the same input does
not duplicate facts and removed source rows do not remain in the warehouse.
An empty or invalid CSV is rejected before the existing warehouse is changed.

## Input format

The CSV must include these columns:

| Column | Meaning |
| --- | --- |
| `transaction_id` | Retail transaction identifier |
| `sale_date` | Sale date in `YYYY-MM-DD` format |
| `customer_id` | Customer identifier |
| `product_id` | Product identifier |
| `product_name` | Product name |
| `category` | Product category |
| `quantity` | Positive whole-number quantity |
| `unit_price` | Non-negative unit price |
| `region` | Sales region |

Each row represents one product line. A `(transaction_id, product_id)` pair
must be unique, and a product ID must always map to the same name and category
within a file.

## Warehouse tables

- `dim_date`: date, year, month, and day attributes
- `dim_customer`: customer identifiers
- `dim_product`: product identifiers, names, and categories
- `fact_sales`: transaction line, dimension keys, quantity, unit price, and
  calculated total amount

## Test

```bash
python -m unittest discover -s tests -v
```

The pipeline uses only Python's standard library; no dependency installation is
required.
