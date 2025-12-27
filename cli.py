#!/usr/bin/env python3
"""Command-line interface for MarketPulse."""

import argparse
import sys
import logging
from pathlib import Path
import pandas as pd

from ingest import load_historical_data, normalize_data
from metrics.compute import compute_all_metrics
from validation.checks import validate_data_quality, validate_metrics
from anomalies.detector import detect_anomalies
from warehouse import create_warehouse, load_data_to_warehouse, query_warehouse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def cmd_ingest(args):
    """Ingest and normalize stock data."""
    logger.info(f"Ingesting data from {args.input_file}")
    
    try:
        # Load raw data
        raw_df = load_historical_data(args.input_file)
        logger.info(f"Loaded {len(raw_df)} rows")
        
        # Normalize data
        normalized_df = normalize_data(raw_df)
        logger.info(f"Normalized to {len(normalized_df)} rows")
        
        # Validate
        validation = validate_data_quality(normalized_df)
        
        if validation['errors']:
            logger.error("Data validation failed:")
            for error in validation['errors']:
                logger.error(f"  - {error}")
            sys.exit(1)
        
        if validation['warnings']:
            logger.warning("Data validation warnings:")
            for warning in validation['warnings']:
                logger.warning(f"  - {warning}")
        
        # Save normalized data
        output_path = Path(args.output_file) if args.output_file else Path('data_normalized.csv')
        normalized_df.to_csv(output_path, index=False)
        logger.info(f"Saved normalized data to {output_path}")
        
        return normalized_df
        
    except Exception as e:
        logger.error(f"Ingestion failed: {e}", exc_info=True)
        sys.exit(1)


def cmd_compute_metrics(args):
    """Compute financial metrics from normalized data."""
    logger.info(f"Computing metrics from {args.input_file}")
    
    try:
        # Load normalized data
        df = pd.read_csv(args.input_file)
        df['date'] = pd.to_datetime(df['date'])
        
        # Compute all metrics
        metrics_df = compute_all_metrics(df)
        
        # Validate metrics
        validation = validate_metrics(metrics_df)
        if validation['warnings']:
            logger.warning("Metric validation warnings:")
            for warning in validation['warnings']:
                logger.warning(f"  - {warning}")
        
        # Save metrics
        output_path = Path(args.output_file) if args.output_file else Path('metrics.csv')
        metrics_df.to_csv(output_path, index=False)
        logger.info(f"Saved metrics to {output_path}")
        
        return metrics_df
        
    except Exception as e:
        logger.error(f"Metrics computation failed: {e}", exc_info=True)
        sys.exit(1)


def cmd_detect_anomalies(args):
    """Detect anomalies in metrics data."""
    logger.info(f"Detecting anomalies from {args.input_file}")
    
    try:
        # Load metrics data
        metrics_df = pd.read_csv(args.input_file)
        metrics_df['date'] = pd.to_datetime(metrics_df['date'])
        
        # Detect anomalies
        anomalies_df = detect_anomalies(
            metrics_df,
            z_threshold=args.z_threshold,
            window=args.window
        )
        
        # Save anomalies
        output_path = Path(args.output_file) if args.output_file else Path('anomalies.csv')
        anomalies_df.to_csv(output_path, index=False)
        logger.info(f"Detected {len(anomalies_df)} anomalies, saved to {output_path}")
        
        # Print summary
        if not anomalies_df.empty:
            print("\nAnomaly Summary:")
            print(f"Total anomalies: {len(anomalies_df)}")
            if 'anomaly_type' in anomalies_df.columns:
                print("\nBy type:")
                print(anomalies_df['anomaly_type'].value_counts())
        
        return anomalies_df
        
    except Exception as e:
        logger.error(f"Anomaly detection failed: {e}", exc_info=True)
        sys.exit(1)


def cmd_load_warehouse(args):
    """Load data into DuckDB warehouse."""
    logger.info(f"Loading data into warehouse: {args.db_path}")
    
    try:
        warehouse = create_warehouse(args.db_path)
        
        # Load normalized data
        if args.data_file:
            logger.info(f"Loading data from {args.data_file}")
            df = pd.read_csv(args.data_file)
            df['date'] = pd.to_datetime(df['date'])
            load_data_to_warehouse(warehouse, 'stock_data', df)
        
        # Load metrics
        if args.metrics_file:
            logger.info(f"Loading metrics from {args.metrics_file}")
            metrics_df = pd.read_csv(args.metrics_file)
            metrics_df['date'] = pd.to_datetime(metrics_df['date'])
            load_data_to_warehouse(warehouse, 'metrics', metrics_df)
        
        # Load anomalies
        if args.anomalies_file:
            logger.info(f"Loading anomalies from {args.anomalies_file}")
            anomalies_df = pd.read_csv(args.anomalies_file)
            if 'date' in anomalies_df.columns:
                anomalies_df['date'] = pd.to_datetime(anomalies_df['date'])
            load_data_to_warehouse(warehouse, 'anomalies', anomalies_df)
        
        warehouse.close()
        logger.info("Warehouse loading complete")
        
    except Exception as e:
        logger.error(f"Warehouse loading failed: {e}", exc_info=True)
        sys.exit(1)


def cmd_query(args):
    """Execute SQL query against warehouse."""
    logger.info(f"Executing query against {args.db_path}")
    
    try:
        warehouse = create_warehouse(args.db_path)
        
        # Execute query
        result_df = query_warehouse(warehouse, args.query)
        
        # Print results
        print("\nQuery Results:")
        print("=" * 80)
        print(result_df.to_string())
        print("=" * 80)
        print(f"\nRows returned: {len(result_df)}")
        
        warehouse.close()
        
        return result_df
        
    except Exception as e:
        logger.error(f"Query failed: {e}", exc_info=True)
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='MarketPulse: Equity analytics and risk monitoring pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Ingest raw stock data
  marketpulse ingest data.csv -o data_normalized.csv
  
  # Compute metrics
  marketpulse compute-metrics data_normalized.csv -o metrics.csv
  
  # Detect anomalies
  marketpulse detect-anomalies metrics.csv -o anomalies.csv
  
  # Load into warehouse
  marketpulse load-warehouse --data data_normalized.csv --metrics metrics.csv
  
  # Query warehouse
  marketpulse query "SELECT * FROM metrics WHERE date > '2023-01-01'"
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Ingest command
    ingest_parser = subparsers.add_parser('ingest', help='Ingest and normalize stock data')
    ingest_parser.add_argument('input_file', help='Path to input CSV file')
    ingest_parser.add_argument('-o', '--output-file', help='Output file path (default: data_normalized.csv)')
    ingest_parser.set_defaults(func=cmd_ingest)
    
    # Compute metrics command
    metrics_parser = subparsers.add_parser('compute-metrics', help='Compute financial metrics')
    metrics_parser.add_argument('input_file', help='Path to normalized data CSV')
    metrics_parser.add_argument('-o', '--output-file', help='Output file path (default: metrics.csv)')
    metrics_parser.set_defaults(func=cmd_compute_metrics)
    
    # Detect anomalies command
    anomalies_parser = subparsers.add_parser('detect-anomalies', help='Detect anomalies in metrics')
    anomalies_parser.add_argument('input_file', help='Path to metrics CSV')
    anomalies_parser.add_argument('-o', '--output-file', help='Output file path (default: anomalies.csv)')
    anomalies_parser.add_argument('--z-threshold', type=float, default=3.0,
                                  help='Z-score threshold for anomalies (default: 3.0)')
    anomalies_parser.add_argument('--window', type=int, default=30,
                                  help='Rolling window size (default: 30)')
    anomalies_parser.set_defaults(func=cmd_detect_anomalies)
    
    # Load warehouse command
    warehouse_parser = subparsers.add_parser('load-warehouse', help='Load data into DuckDB warehouse')
    warehouse_parser.add_argument('--db-path', default='marketpulse.duckdb',
                                   help='Path to DuckDB database (default: marketpulse.duckdb)')
    warehouse_parser.add_argument('--data-file', help='Path to normalized data CSV')
    warehouse_parser.add_argument('--metrics-file', help='Path to metrics CSV')
    warehouse_parser.add_argument('--anomalies-file', help='Path to anomalies CSV')
    warehouse_parser.set_defaults(func=cmd_load_warehouse)
    
    # Query command
    query_parser = subparsers.add_parser('query', help='Execute SQL query against warehouse')
    query_parser.add_argument('query', help='SQL query to execute')
    query_parser.add_argument('--db-path', default='marketpulse.duckdb',
                              help='Path to DuckDB database (default: marketpulse.duckdb)')
    query_parser.set_defaults(func=cmd_query)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    args.func(args)


if __name__ == '__main__':
    main()

