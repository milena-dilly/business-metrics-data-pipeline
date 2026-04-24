# Scalable Data Pipeline for Business Metrics

This project is a production-style Python ETL pipeline that ingests business transaction data from structured sources, standardizes and validates it, computes analytics-ready metrics, and stores both raw and curated outputs in PostgreSQL.

The implementation is intentionally practical rather than overengineered. It uses a modular package layout, environment-based configuration, JSON logging, schema validation with Pydantic, and a clear extract -> transform -> validate -> load execution path.

## Repository Readiness

This repository is ready to publish on GitHub. It includes:

- modular ETL code with realistic input data
- environment-based configuration
- Docker assets for PostgreSQL and the app
- unit tests for transformation logic
- a GitHub Actions CI workflow that validates syntax and runs tests on Python 3.11, 3.12, and 3.13

## Architecture Overview

The pipeline follows a layered ETL design:

1. Extract
   - Reads realistic transaction data from `app/data/sales_transactions.csv`
   - Includes an optional simulated API extractor to show how new sources can plug in
2. Transform
   - Normalizes strings and types
   - Handles missing values
   - Computes revenue and aggregation metrics
   - Removes duplicate transactions
3. Validate
   - Uses Pydantic models to enforce schema and business rules
   - Logs invalid rows without crashing the whole run unless all rows fail
4. Load
   - Writes raw data to a `raw` schema
   - Writes curated transactions and analytics outputs to an `analytics` schema

## Project Structure

```text
.
├── app
│   ├── data
│   │   └── sales_transactions.csv
│   ├── extract
│   │   ├── api_extractor.py
│   │   └── csv_extractor.py
│   ├── load
│   │   └── postgres_loader.py
│   ├── models
│   │   └── schemas.py
│   ├── transform
│   │   └── metrics_pipeline.py
│   ├── utils
│   │   ├── config.py
│   │   ├── db.py
│   │   └── logger.py
│   └── main.py
├── tests
│   └── test_transformations.py
├── .env.example
├── docker-compose.yml
├── Dockerfile
├── main.py
├── README.md
└── requirements.txt
```

## Data Flow

The source dataset represents sales transactions from multiple channels and regions. Each record includes customer, order, pricing, discount, and fulfillment attributes.

Pipeline flow:

1. `CSVExtractor` loads transaction rows into a Pandas DataFrame
2. `MetricsTransformer` standardizes columns, parses timestamps, fills missing values, and calculates:
   - `revenue`
   - `gross_sales`
   - `discount_amount`
3. The transformer generates downstream business outputs:
   - curated transaction table
   - daily sales metrics by date, region, and sales channel
   - customer order metrics
4. `PostgresLoader` creates schemas if needed and persists the tables into PostgreSQL

## Example Dataset

The included dataset is stored at `app/data/sales_transactions.csv` and contains realistic columns:

- `transaction_id`
- `order_id`
- `customer_id`
- `order_date`
- `sales_channel`
- `region`
- `product_category`
- `product_sku`
- `quantity`
- `unit_price`
- `discount_pct`
- `payment_method`
- `order_status`
- `shipping_fee`

Example row:

```csv
TXN-1001,ORD-5001,CUST-101,2026-04-01 09:15:00,Online,North,Electronics,ELX-1001,1,899.99,0.05,credit_card,completed,14.99
```

## Output Tables

After a successful run, the project creates:

- `raw.sales_transactions_raw`
- `analytics.sales_transactions_curated`
- `analytics.daily_sales_metrics`
- `analytics.customer_order_metrics`

Example curated transaction output:

```json
{
  "transaction_id": "txn-1001",
  "order_id": "ord-5001",
  "customer_id": "cust-101",
  "order_date": "2026-04-01T09:15:00",
  "sales_channel": "online",
  "region": "north",
  "product_category": "electronics",
  "product_sku": "elx-1001",
  "quantity": 1,
  "unit_price": 899.99,
  "discount_pct": 0.05,
  "payment_method": "credit_card",
  "order_status": "completed",
  "shipping_fee": 14.99,
  "revenue": 869.98
}
```

Example daily metrics output:

```json
{
  "metric_date": "2026-04-01",
  "region": "north",
  "sales_channel": "online",
  "total_orders": 1,
  "total_units": 1,
  "gross_revenue": 869.98,
  "average_order_value": 869.98
}
```

## Tech Decisions

- Python 3.11+: modern typing support and strong library compatibility
- Pandas: fast iteration for medium-scale structured business datasets
- SQLAlchemy + psycopg2: clean PostgreSQL connectivity with reliable DataFrame loading
- Pydantic: schema validation and row-level data quality enforcement
- `logging`: JSON-formatted logs that work well in local runs and containers
- `.env`: keeps runtime configuration externalized and deployment-friendly

## Local Setup

### 1. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Or with the included `Makefile`:

```bash
make venv
make install
```

### 2. Configure environment

```bash
cp .env.example .env
```

Update `SOURCE_CSV_PATH` if needed. For local execution from the repository root, this value can be:

```env
SOURCE_CSV_PATH=/absolute/path/to/app/data/sales_transactions.csv
```

### 3. Start PostgreSQL

Using Docker:

```bash
docker compose up -d postgres
```

### 4. Run the pipeline

```bash
.venv/bin/python main.py
```

Optional simulated API run:

```bash
.venv/bin/python main.py --use-api
```

## Running Tests

```bash
.venv/bin/python -m pytest -q
```

You can also run:

```bash
make lint
make test
```

## Scheduling Simulation

The pipeline is intentionally runnable as a single CLI job so it can be scheduled by cron, Airflow, Prefect, or another orchestrator. A cron-style example is documented in `app/main.py`.

## Data Quality Checks

The pipeline includes several practical checks:

- required source column enforcement
- duplicate transaction removal
- positive quantity enforcement
- discount percentage bounds
- non-negative monetary fields
- validation error logging for rejected rows

## Docker Support

To run the full stack with PostgreSQL and the pipeline container:

```bash
cp .env.example .env
docker compose up --build
```

The default `SOURCE_CSV_PATH=app/data/sales_transactions.csv` already works for both local execution from the repository root and container execution inside `/project`.

## GitHub Publishing Checklist

Before pushing to GitHub, the recommended final local checks are:

```bash
make lint
make test
.venv/bin/python main.py
```

If you want a full container validation too:

```bash
docker compose up --build
```

## Real-World Extension Ideas

- incremental loads using watermark columns
- audit tables with pipeline run metadata
- dbt models downstream of the analytics schema
- orchestration with Airflow
- source-to-target reconciliation checks
