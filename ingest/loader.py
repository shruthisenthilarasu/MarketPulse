"""Data loading and normalization functions."""

import pandas as pd
from pathlib import Path
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

# Expected column mappings for common variations
COLUMN_MAPPINGS = {
    'date': 'date',
    'Date': 'date',
    'DATE': 'date',
    'open': 'open',
    'Open': 'open',
    'OPEN': 'open',
    'high': 'high',
    'High': 'high',
    'HIGH': 'high',
    'low': 'low',
    'Low': 'low',
    'LOW': 'low',
    'close': 'close',
    'Close': 'close',
    'CLOSE': 'close',
    'volume': 'volume',
    'Volume': 'volume',
    'VOLUME': 'volume',
    'adj close': 'adj_close',
    'Adj Close': 'adj_close',
    'Adj. Close': 'adj_close',
}


def load_historical_data(file_path: str) -> pd.DataFrame:
    """Load historical stock data from CSV file.
    
    Args:
        file_path: Path to the CSV file containing historical stock data
        
    Returns:
        DataFrame with raw stock data
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file cannot be parsed
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {file_path}")
    
    try:
        df = pd.read_csv(file_path, encoding='utf-8')
        logger.info(f"Loaded {len(df)} rows from {file_path}")
        return df
    except UnicodeDecodeError:
        # Try with different encoding
        df = pd.read_csv(file_path, encoding='latin-1')
        logger.info(f"Loaded {len(df)} rows from {file_path} (latin-1 encoding)")
        return df
    except Exception as e:
        raise ValueError(f"Error loading data from {file_path}: {e}")


def normalize_data(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names and data types.
    
    Standardizes column names to lowercase with underscores and ensures
    proper data types (date as datetime, numeric columns as float).
    
    Args:
        df: Raw DataFrame with potentially inconsistent column names
        
    Returns:
        Normalized DataFrame with standardized columns and types
        
    Raises:
        ValueError: If required columns are missing
    """
    df = df.copy()
    
    # Normalize column names
    df.columns = df.columns.str.strip()
    normalized_columns = {}
    for col in df.columns:
        normalized = COLUMN_MAPPINGS.get(col, col.lower().replace(' ', '_'))
        normalized_columns[col] = normalized
    
    df.rename(columns=normalized_columns, inplace=True)
    
    # Required columns
    required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Missing required columns: {missing_cols}. "
            f"Available columns: {list(df.columns)}"
        )
    
    # Convert date column to datetime
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    
    # Remove rows with invalid dates
    invalid_dates = df['date'].isna()
    if invalid_dates.any():
        n_invalid = invalid_dates.sum()
        logger.warning(f"Dropping {n_invalid} rows with invalid dates")
        df = df[~invalid_dates].copy()
    
    # Convert numeric columns
    numeric_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Sort by date
    df = df.sort_values('date').reset_index(drop=True)
    
    # Remove duplicate dates (keep last)
    duplicates = df['date'].duplicated(keep='last')
    if duplicates.any():
        n_dupes = duplicates.sum()
        logger.warning(f"Removing {n_dupes} duplicate date entries")
        df = df[~duplicates].copy()
    
    logger.info(f"Normalized data: {len(df)} rows, columns: {list(df.columns)}")
    return df

