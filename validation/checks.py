"""Data quality and validation checks."""

import pandas as pd
import numpy as np
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Raised when data validation fails."""
    pass


class ValidationWarning(Exception):
    """Raised when data validation produces warnings."""
    pass


def check_missing_dates(df: pd.DataFrame, date_col: str = 'date') -> List[str]:
    """Check for missing dates in a time series.
    
    Identifies gaps in the date sequence that might indicate data issues.
    
    Args:
        df: DataFrame with date column
        date_col: Name of the date column
        
    Returns:
        List of warning messages about missing dates
    """
    warnings = []
    
    if date_col not in df.columns:
        warnings.append(f"Date column '{date_col}' not found")
        return warnings
    
    dates = pd.to_datetime(df[date_col])
    dates = dates.sort_values()
    
    # Check for duplicate dates
    duplicates = dates.duplicated()
    if duplicates.any():
        n_dupes = duplicates.sum()
        warnings.append(f"Found {n_dupes} duplicate dates")
    
    # Check for gaps (assuming daily data)
    date_diff = dates.diff()
    expected_diff = pd.Timedelta(days=1)
    
    # Allow for weekends/holidays (gaps of 2-4 days are normal)
    large_gaps = date_diff > pd.Timedelta(days=5)
    if large_gaps.any():
        n_gaps = large_gaps.sum()
        warnings.append(
            f"Found {n_gaps} date gaps > 5 days (may indicate missing data)"
        )
    
    return warnings


def check_price_validity(df: pd.DataFrame) -> List[str]:
    """Check for invalid price values.
    
    Args:
        df: DataFrame with price columns (open, high, low, close)
        
    Returns:
        List of error/warning messages
    """
    errors = []
    warnings = []
    
    price_cols = ['open', 'high', 'low', 'close']
    missing_cols = [col for col in price_cols if col not in df.columns]
    if missing_cols:
        errors.append(f"Missing price columns: {missing_cols}")
        return errors
    
    # Check for negative or zero prices
    for col in price_cols:
        negative = (df[col] <= 0).sum()
        if negative > 0:
            errors.append(f"Found {negative} rows with non-positive {col} prices")
    
    # Check high >= low
    invalid_hl = df['high'] < df['low']
    if invalid_hl.any():
        n_invalid = invalid_hl.sum()
        errors.append(f"Found {n_invalid} rows where high < low")
    
    # Check prices are within reasonable bounds (high/low should contain open/close)
    invalid_open = (df['open'] < df['low']) | (df['open'] > df['high'])
    invalid_close = (df['close'] < df['low']) | (df['close'] > df['high'])
    
    if invalid_open.any():
        n_invalid = invalid_open.sum()
        errors.append(f"Found {n_invalid} rows where open is outside [low, high]")
    
    if invalid_close.any():
        n_invalid = invalid_close.sum()
        errors.append(f"Found {n_invalid} rows where close is outside [low, high]")
    
    # Check for extreme price changes (warnings, not errors)
    if 'close' in df.columns and len(df) > 1:
        pct_change = df['close'].pct_change().abs()
        extreme = pct_change > 0.5  # >50% change
        if extreme.any():
            n_extreme = extreme.sum()
            warnings.append(
                f"Found {n_extreme} days with >50% price change (may be data errors)"
            )
    
    return errors + warnings


def check_volume_validity(df: pd.DataFrame) -> List[str]:
    """Check for invalid volume values.
    
    Args:
        df: DataFrame with volume column
        
    Returns:
        List of warning messages
    """
    warnings = []
    
    if 'volume' not in df.columns:
        warnings.append("Volume column not found")
        return warnings
    
    # Check for zero or negative volume
    zero_volume = (df['volume'] <= 0).sum()
    if zero_volume > 0:
        warnings.append(f"Found {zero_volume} rows with zero or negative volume")
    
    # Check for extremely high volume (potential data errors)
    if len(df) > 0:
        volume_median = df['volume'].median()
        if volume_median > 0:
            extreme_volume = df['volume'] > (volume_median * 100)
            if extreme_volume.any():
                n_extreme = extreme_volume.sum()
                warnings.append(
                    f"Found {n_extreme} rows with volume > 100x median "
                    "(may indicate data errors)"
                )
    
    return warnings


def validate_data_quality(df: pd.DataFrame) -> Dict[str, Any]:
    """Run comprehensive data quality checks.
    
    Args:
        df: DataFrame to validate
        
    Returns:
        Dictionary with validation results:
        {
            'valid': bool,
            'errors': List[str],
            'warnings': List[str]
        }
    """
    errors = []
    warnings = []
    
    # Check for empty dataframe
    if df.empty:
        errors.append("DataFrame is empty")
        return {'valid': False, 'errors': errors, 'warnings': warnings}
    
    # Run all checks
    warnings.extend(check_missing_dates(df))
    price_issues = check_price_validity(df)
    # Separate errors from warnings
    for issue in price_issues:
        if 'Found' in issue and ('non-positive' in issue or 'outside' in issue or '<' in issue):
            errors.append(issue)
        else:
            warnings.append(issue)
    
    warnings.extend(check_volume_validity(df))
    
    # Check for excessive missing values
    missing_pct = df.isnull().sum() / len(df)
    high_missing = missing_pct[missing_pct > 0.1]
    if not high_missing.empty:
        for col, pct in high_missing.items():
            warnings.append(f"Column '{col}' has {pct:.1%} missing values")
    
    valid = len(errors) == 0
    
    result = {
        'valid': valid,
        'errors': errors,
        'warnings': warnings
    }
    
    if errors:
        logger.error(f"Data validation failed with {len(errors)} errors")
    if warnings:
        logger.warning(f"Data validation produced {len(warnings)} warnings")
    
    return result


def validate_metrics(metrics_df: pd.DataFrame) -> Dict[str, Any]:
    """Validate computed metrics for sanity.
    
    Args:
        metrics_df: DataFrame with computed metrics
        
    Returns:
        Dictionary with validation results
    """
    warnings = []
    
    # Check for NaN values in critical metrics
    critical_cols = ['daily_return', 'cumulative_return', 'drawdown']
    for col in critical_cols:
        if col in metrics_df.columns:
            n_nan = metrics_df[col].isna().sum()
            if n_nan > 0:
                warnings.append(f"Found {n_nan} NaN values in {col}")
    
    # Check volatility values are reasonable (0-200% annualized)
    vol_cols = [col for col in metrics_df.columns if col.startswith('volatility_')]
    for col in vol_cols:
        if col in metrics_df.columns:
            extreme_vol = (metrics_df[col] > 2.0).sum()  # >200% annualized
            if extreme_vol > 0:
                warnings.append(
                    f"Found {extreme_vol} periods with {col} > 200% "
                    "(may indicate data issues)"
                )
    
    # Check drawdowns are negative or zero
    if 'drawdown' in metrics_df.columns:
        positive_dd = (metrics_df['drawdown'] > 0).sum()
        if positive_dd > 0:
            warnings.append(
                f"Found {positive_dd} periods with positive drawdown "
                "(should be <= 0)"
            )
    
    return {
        'valid': len(warnings) == 0,
        'warnings': warnings
    }

