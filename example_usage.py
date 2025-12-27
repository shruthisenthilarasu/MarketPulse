#!/usr/bin/env python3
"""Example usage script for MarketPulse.

This script demonstrates the basic workflow of MarketPulse:
1. Ingest raw stock data
2. Compute financial metrics
3. Detect anomalies
4. Load into warehouse
5. Query with SQL

To use this script, you need a CSV file with stock data.
Example CSV format:
    date,open,high,low,close,volume
    2023-01-01,150.0,152.5,149.5,151.0,1000000
    2023-01-02,151.0,153.0,150.5,152.5,1200000
"""

import sys
from pathlib import Path
import logging

from ingest import load_historical_data, normalize_data
from metrics.compute import compute_all_metrics
from validation.checks import validate_data_quality
from anomalies.detector import detect_anomalies
from warehouse import create_warehouse, load_data_to_warehouse, query_warehouse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Example workflow."""
    # Check for input file
    if len(sys.argv) < 2:
        print("Usage: python example_usage.py <input_csv_file>")
        print("\nExample:")
        print("  python example_usage.py data/JPM_historical_5year.csv")
        sys.exit(1)
    
    input_file = sys.argv[1]
    
    if not Path(input_file).exists():
        print(f"Error: File not found: {input_file}")
        sys.exit(1)
    
    logger.info("=" * 80)
    logger.info("MarketPulse Example Workflow")
    logger.info("=" * 80)
    
    # Step 1: Ingest
    logger.info("\n[1/5] Ingesting data...")
    raw_df = load_historical_data(input_file)
    normalized_df = normalize_data(raw_df)
    
    # Validate
    validation = validate_data_quality(normalized_df)
    if validation['errors']:
        logger.error("Data validation failed!")
        for error in validation['errors']:
            logger.error(f"  - {error}")
        sys.exit(1)
    
    if validation['warnings']:
        logger.warning("Data validation warnings:")
        for warning in validation['warnings']:
            logger.warning(f"  - {warning}")
    
    logger.info(f"✓ Ingested {len(normalized_df)} rows")
    
    # Step 2: Compute metrics
    logger.info("\n[2/5] Computing metrics...")
    metrics_df = compute_all_metrics(normalized_df)
    logger.info(f"✓ Computed metrics for {len(metrics_df)} periods")
    logger.info(f"  Columns: {list(metrics_df.columns)}")
    
    # Step 3: Detect anomalies
    logger.info("\n[3/5] Detecting anomalies...")
    anomalies_df = detect_anomalies(metrics_df, z_threshold=3.0, window=30)
    logger.info(f"✓ Detected {len(anomalies_df)} anomalies")
    
    # Step 4: Load into warehouse
    logger.info("\n[4/5] Loading into warehouse...")
    warehouse = create_warehouse('marketpulse.duckdb')
    load_data_to_warehouse(warehouse, 'stock_data', normalized_df)
    load_data_to_warehouse(warehouse, 'metrics', metrics_df)
    if not anomalies_df.empty:
        load_data_to_warehouse(warehouse, 'anomalies', anomalies_df)
    logger.info("✓ Data loaded into warehouse")
    
    # Step 5: Example queries
    logger.info("\n[5/5] Running example queries...")
    
    # Query 1: Recent metrics
    query1 = """
    SELECT 
        date,
        close,
        daily_return * 100 as daily_return_pct,
        volatility_30d * 100 as vol_30d_pct,
        drawdown * 100 as drawdown_pct
    FROM metrics
    ORDER BY date DESC
    LIMIT 10
    """
    result1 = query_warehouse(warehouse, query1)
    logger.info("\n✓ Query 1: Recent metrics (last 10 days)")
    print(result1.to_string(index=False))
    
    # Query 2: Summary statistics
    query2 = """
    SELECT 
        COUNT(*) as total_days,
        AVG(daily_return) * 100 as avg_daily_return_pct,
        STDDEV(daily_return) * 100 as std_daily_return_pct,
        MIN(drawdown) * 100 as max_drawdown_pct,
        AVG(volatility_30d) * 100 as avg_volatility_30d_pct
    FROM metrics
    WHERE daily_return IS NOT NULL
    """
    result2 = query_warehouse(warehouse, query2)
    logger.info("\n✓ Query 2: Summary statistics")
    print(result2.to_string(index=False))
    
    # Query 3: Anomalies (if any)
    if not anomalies_df.empty:
        query3 = """
        SELECT 
            date,
            anomaly_type,
            reason
        FROM anomalies
        ORDER BY date DESC
        LIMIT 5
        """
        result3 = query_warehouse(warehouse, query3)
        logger.info("\n✓ Query 3: Recent anomalies")
        print(result3.to_string(index=False))
    
    warehouse.close()
    
    logger.info("\n" + "=" * 80)
    logger.info("Workflow complete!")
    logger.info("=" * 80)
    logger.info("\nNext steps:")
    logger.info("  - Explore data: python cli.py query 'SELECT * FROM metrics LIMIT 10'")
    logger.info("  - Launch dashboard: streamlit run dashboard/app.py")
    logger.info("  - See README.md for more examples")


if __name__ == '__main__':
    main()

