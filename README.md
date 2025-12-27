# MarketPulse

**MarketPulse** is an end-to-end equity analytics and risk monitoring pipeline that ingests historical stock market data, transforms raw price and volume data into structured financial metrics, and exposes those metrics via a SQL-first query interface and optional dashboard.

> **Note**: This is NOT a trading bot or stock prediction project. It is an analytics pipeline focused on metrics, risk signals, and explainability.

## Overview

MarketPulse is designed for financial data analysts, risk managers, and researchers who need to:
- Ingest and normalize stock market data from various sources
- Compute standardized financial metrics (returns, volatility, drawdowns)
- Detect statistical anomalies in market behavior
- Query and analyze data using SQL
- Visualize metrics and anomalies through an interactive dashboard

## Architecture

MarketPulse follows a modular, production-oriented design with clear separation of concerns:

```
MarketPulse/
├── ingest/              # Data loading and normalization
│   ├── __init__.py
│   └── loader.py        # CSV loading, column normalization, type conversion
├── metrics/             # Financial metric computation
│   ├── __init__.py
│   ├── returns.py       # Daily and cumulative returns
│   ├── volatility.py    # Rolling volatility (7d, 30d, 90d)
│   ├── drawdowns.py     # Drawdown calculations
│   ├── volume.py        # Volume-adjusted metrics
│   └── compute.py       # Orchestrator for all metrics
├── validation/          # Data quality checks
│   ├── __init__.py
│   └── checks.py        # Missing dates, price validity, volume checks
├── anomalies/           # Statistical anomaly detection
│   ├── __init__.py
│   └── detector.py      # Z-score based anomaly detection
├── warehouse/           # DuckDB data warehouse
│   ├── __init__.py
│   └── db.py            # Schema management, query interface
├── dashboard/           # Streamlit dashboard (optional)
│   └── app.py           # Interactive visualization
├── cli.py               # Command-line interface
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## Design Principles

1. **Modularity**: Each component (ingestion, metrics, validation, anomalies) is independent and testable
2. **SQL-First**: All computed data is stored in DuckDB for ad-hoc SQL analysis
3. **Metric-Driven**: Similar to sales analytics or log analytics systems, focused on computed metrics
4. **Correctness**: Emphasis on data validation, error handling, and reproducibility
5. **Explainability**: Anomalies include context explaining why they were flagged

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. Clone or download this repository:
```bash
cd "Market Pulse"
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Verify installation:
```bash
python cli.py --help
```

## Quick Start

### 1. Prepare Your Data

MarketPulse expects CSV files with the following columns:
- `date` (or `Date`): Date in YYYY-MM-DD format
- `open`, `high`, `low`, `close`: Price data
- `volume`: Trading volume

Example data format:
```csv
date,open,high,low,close,volume
2023-01-01,150.0,152.5,149.5,151.0,1000000
2023-01-02,151.0,153.0,150.5,152.5,1200000
```

### 2. Ingest Data

Normalize and validate your raw stock data:

```bash
python cli.py ingest data.csv -o data_normalized.csv
```

This will:
- Load the CSV file
- Normalize column names (handles variations like `Date`, `DATE`, `date`)
- Convert data types (dates to datetime, prices to float)
- Validate data quality (check for missing dates, invalid prices, etc.)
- Save normalized data

### 3. Compute Metrics

Calculate financial metrics from normalized data:

```bash
python cli.py compute-metrics data_normalized.csv -o metrics.csv
```

This computes:
- **Daily returns**: Percentage change day-over-day
- **Cumulative returns**: Total return from first date
- **Rolling volatility**: 7-day, 30-day, and 90-day annualized volatility
- **Drawdowns**: Peak-to-trough decline percentages
- **Volume-adjusted movement**: Price change weighted by volume

### 4. Detect Anomalies

Identify statistical anomalies in the metrics:

```bash
python cli.py detect-anomalies metrics.csv -o anomalies.csv --z-threshold 3.0
```

This detects:
- **Volatility spikes**: Unusual return volatility using rolling z-scores
- **Volume-price divergence**: Periods where volume and price movement diverge unusually

### 5. Load into Warehouse

Load all data into DuckDB for SQL querying:

```bash
python cli.py load-warehouse \
  --data-file data_normalized.csv \
  --metrics-file metrics.csv \
  --anomalies-file anomalies.csv
```

### 6. Query with SQL

Execute ad-hoc SQL queries:

```bash
python cli.py query "SELECT * FROM metrics WHERE date > '2023-01-01' ORDER BY date DESC LIMIT 10"
```

## Metrics Reference

### Returns

- **`daily_return`**: Daily percentage return (decimal, e.g., 0.02 = 2%)
- **`cumulative_return`**: Cumulative return from first date (decimal)

### Volatility

- **`volatility_7d`**: 7-day rolling annualized volatility
- **`volatility_30d`**: 30-day rolling annualized volatility
- **`volatility_90d`**: 90-day rolling annualized volatility

Volatility is computed as the standard deviation of returns, annualized by multiplying by √252 (trading days per year).

### Drawdowns

- **`drawdown`**: Current drawdown percentage (negative values, e.g., -0.15 = 15% below peak)
- **Max drawdown**: The maximum drawdown can be computed via SQL: `SELECT MIN(drawdown) FROM metrics`

### Volume Metrics

- **`volume_adjusted_movement`**: Absolute price change multiplied by log(volume), identifying significant moves

## Example SQL Queries

### Recent Performance
```sql
SELECT 
    date,
    close,
    daily_return * 100 as daily_return_pct,
    cumulative_return * 100 as total_return_pct,
    drawdown * 100 as drawdown_pct
FROM metrics
ORDER BY date DESC
LIMIT 20;
```

### Volatility Analysis
```sql
SELECT 
    date,
    volatility_7d * 100 as vol_7d_pct,
    volatility_30d * 100 as vol_30d_pct,
    volatility_90d * 100 as vol_90d_pct
FROM metrics
WHERE volatility_30d > 0.3
ORDER BY volatility_30d DESC;
```

### Worst Drawdowns
```sql
SELECT 
    date,
    close,
    drawdown * 100 as drawdown_pct
FROM metrics
WHERE drawdown < -0.1
ORDER BY drawdown ASC
LIMIT 10;
```

### Anomaly Analysis
```sql
SELECT 
    a.date,
    a.anomaly_type,
    a.reason,
    m.close,
    m.daily_return * 100 as return_pct
FROM anomalies a
JOIN metrics m ON a.date = m.date
ORDER BY a.date DESC;
```

### Correlation Analysis
```sql
SELECT 
    CORR(daily_return, volume_adjusted_movement) as price_volume_corr,
    CORR(daily_return, volatility_30d) as return_vol_corr
FROM metrics;
```

## Dashboard

Launch the interactive Streamlit dashboard:

```bash
streamlit run dashboard/app.py
```

The dashboard provides:
- **Overview**: Key performance indicators, price charts, returns distribution
- **Metrics**: Volatility trends, drawdown analysis, cumulative returns
- **Anomalies**: Anomaly timeline, type distribution, detailed table
- **Analysis**: SQL query interface with example queries

## CLI Reference

### `ingest`
Ingest and normalize stock data.

```bash
python cli.py ingest <input_file> [-o <output_file>]
```

**Arguments:**
- `input_file`: Path to input CSV file
- `-o, --output-file`: Output file path (default: `data_normalized.csv`)

### `compute-metrics`
Compute financial metrics from normalized data.

```bash
python cli.py compute-metrics <input_file> [-o <output_file>]
```

**Arguments:**
- `input_file`: Path to normalized data CSV
- `-o, --output-file`: Output file path (default: `metrics.csv`)

### `detect-anomalies`
Detect anomalies in metrics data.

```bash
python cli.py detect-anomalies <input_file> [-o <output_file>] [--z-threshold <threshold>] [--window <window>]
```

**Arguments:**
- `input_file`: Path to metrics CSV
- `-o, --output-file`: Output file path (default: `anomalies.csv`)
- `--z-threshold`: Z-score threshold for anomalies (default: 3.0)
- `--window`: Rolling window size (default: 30)

### `load-warehouse`
Load data into DuckDB warehouse.

```bash
python cli.py load-warehouse [--db-path <path>] [--data-file <file>] [--metrics-file <file>] [--anomalies-file <file>]
```

**Arguments:**
- `--db-path`: Path to DuckDB database (default: `marketpulse.duckdb`)
- `--data-file`: Path to normalized data CSV
- `--metrics-file`: Path to metrics CSV
- `--anomalies-file`: Path to anomalies CSV

### `query`
Execute SQL query against warehouse.

```bash
python cli.py query "<sql_query>" [--db-path <path>]
```

**Arguments:**
- `sql_query`: SQL query to execute
- `--db-path`: Path to DuckDB database (default: `marketpulse.duckdb`)

## Data Validation

MarketPulse performs comprehensive data quality checks:

### Price Validation
- Non-positive prices (negative or zero)
- Invalid high/low relationships (high < low)
- Prices outside [low, high] range
- Extreme price changes (>50% day-over-day)

### Volume Validation
- Zero or negative volume
- Extremely high volume (>100x median)

### Date Validation
- Duplicate dates
- Large gaps (>5 days, may indicate missing data)

### Metrics Validation
- NaN values in critical metrics
- Extreme volatility values (>200% annualized)
- Positive drawdowns (should be ≤ 0)

Validation results are logged as errors (blocking) or warnings (informational).

## Anomaly Detection

MarketPulse uses statistical anomaly detection based on rolling z-scores:

### Volatility Spikes
Flags periods where absolute returns exceed a z-score threshold (default: 3.0) relative to a rolling window (default: 30 days).

### Volume-Price Divergence
Detects unusual relationships between volume and price movement:
- High volume with low price change
- Low volume with high price change

Anomalies include:
- Date of occurrence
- Anomaly type
- Reason explaining why it was flagged
- Relevant z-scores

## Design Tradeoffs

### Why DuckDB?
- **Fast**: In-process analytical database optimized for OLAP queries
- **SQL-First**: Familiar SQL interface for ad-hoc analysis
- **Zero-Config**: No server setup required, single file database
- **Python Integration**: Native pandas integration

### Why Modular Metrics?
- **Testability**: Each metric can be tested independently
- **Reusability**: Metrics can be used in different contexts
- **Maintainability**: Clear boundaries make code easier to understand and modify

### Why Not Real-Time?
MarketPulse is designed for historical analysis and batch processing. For real-time monitoring, consider:
- Streaming data pipelines (Kafka, Pulsar)
- Time-series databases (InfluxDB, TimescaleDB)
- Real-time anomaly detection services

### Why Not Machine Learning?
MarketPulse focuses on explainable, rule-based metrics and anomaly detection. For prediction tasks, consider:
- Time-series models (ARIMA, LSTM)
- Ensemble methods (Random Forest, XGBoost)
- Deep learning models

## Extending MarketPulse

### Adding New Metrics

1. Create a new function in the appropriate `metrics/` module:
```python
def compute_my_metric(df: pd.DataFrame) -> pd.Series:
    # Your metric computation
    return result
```

2. Add it to `metrics/compute.py`:
```python
metrics_df['my_metric'] = compute_my_metric(df)
```

3. Update `metrics/__init__.py` to export the function.

### Adding New Anomaly Detectors

1. Create a new function in `anomalies/detector.py`:
```python
def detect_my_anomaly(df: pd.DataFrame) -> pd.DataFrame:
    # Your anomaly detection logic
    return results_df
```

2. Add it to `detect_anomalies()` in `anomalies/detector.py`.

### Custom Validation Rules

Add new checks to `validation/checks.py`:
```python
def check_my_rule(df: pd.DataFrame) -> List[str]:
    warnings = []
    # Your validation logic
    return warnings
```

## Troubleshooting

### "Missing required columns" error
Ensure your CSV has columns: `date`, `open`, `high`, `low`, `close`, `volume`. Column names are case-insensitive and spaces are normalized.

### "Data validation failed" error
Check the error messages for specific issues (negative prices, invalid date ranges, etc.). Fix the source data or adjust validation rules.

### "Query failed" error
Ensure you've loaded data into the warehouse first using `load-warehouse`. Check that table names match (`stock_data`, `metrics`, `anomalies`).

### Dashboard not loading
Ensure you've loaded data into the warehouse. Check the database path in the sidebar matches your `marketpulse.duckdb` file location.

## Contributing

MarketPulse is designed to be extended. When contributing:
1. Follow the modular design principles
2. Add validation for new metrics
3. Include docstrings and type hints
4. Update this README with new features

## License

This project is provided as-is for educational and analytical purposes.

## Disclaimer

**MarketPulse is for analytics and research purposes only. It does not provide financial advice, trading signals, or investment recommendations. Always consult with qualified financial professionals before making investment decisions.**

