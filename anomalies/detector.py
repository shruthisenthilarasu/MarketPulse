"""Statistical anomaly detection for financial data."""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

# Default z-score threshold for anomaly detection
DEFAULT_Z_THRESHOLD = 3.0


def compute_rolling_zscore(
    series: pd.Series,
    window: int = 30,
    min_periods: int = 10
) -> pd.Series:
    """Compute rolling z-scores for a time series.
    
    Args:
        series: Time series data
        window: Rolling window size in periods
        min_periods: Minimum periods required for calculation
        
    Returns:
        Series of z-scores
    """
    rolling_mean = series.rolling(window=window, min_periods=min_periods).mean()
    rolling_std = series.rolling(window=window, min_periods=min_periods).std()
    
    # Avoid division by zero
    z_scores = (series - rolling_mean) / (rolling_std + 1e-8)
    
    return z_scores


def detect_volatility_spikes(
    returns: pd.Series,
    z_threshold: float = DEFAULT_Z_THRESHOLD,
    window: int = 30
) -> pd.DataFrame:
    """Detect volatility spikes using rolling z-scores.
    
    Args:
        returns: Series of daily returns
        z_threshold: Z-score threshold for flagging anomalies (default: 3.0)
        window: Rolling window size for z-score calculation (default: 30)
        
    Returns:
        DataFrame with columns: date, return, z_score, is_anomaly, reason
    """
    if returns.empty:
        return pd.DataFrame(columns=['date', 'return', 'z_score', 'is_anomaly', 'reason'])
    
    # Compute absolute returns for volatility
    abs_returns = returns.abs()
    
    # Compute rolling z-scores
    z_scores = compute_rolling_zscore(abs_returns, window=window)
    
    # Flag anomalies
    is_anomaly = np.abs(z_scores) > z_threshold
    
    # Build results
    results = pd.DataFrame({
        'return': returns,
        'abs_return': abs_returns,
        'z_score': z_scores,
        'is_anomaly': is_anomaly
    })
    
    # Add reason for flagged anomalies
    results['reason'] = None
    results.loc[is_anomaly, 'reason'] = (
        f"Volatility spike: |z-score| = {z_scores[is_anomaly].abs().round(2).values}"
    )
    
    # Add date if available in index
    if isinstance(returns.index, pd.DatetimeIndex):
        results['date'] = returns.index
    elif hasattr(returns, 'index') and 'date' in returns.index.names:
        results['date'] = returns.index.get_level_values('date')
    else:
        results['date'] = returns.index
    
    n_anomalies = is_anomaly.sum()
    logger.info(f"Detected {n_anomalies} volatility spike anomalies")
    
    return results[['date', 'return', 'z_score', 'is_anomaly', 'reason']]


def detect_volume_divergence(
    df: pd.DataFrame,
    price_col: str = 'close',
    volume_col: str = 'volume',
    z_threshold: float = DEFAULT_Z_THRESHOLD,
    window: int = 30
) -> pd.DataFrame:
    """Detect unusual volume-price divergence.
    
    Flags periods where volume is unusually high/low relative to price movement.
    
    Args:
        df: DataFrame with price and volume data
        price_col: Column name for price data
        volume_col: Column name for volume data
        z_threshold: Z-score threshold for flagging anomalies
        window: Rolling window size for z-score calculation
        
    Returns:
        DataFrame with anomaly flags and reasons
    """
    if price_col not in df.columns or volume_col not in df.columns:
        return pd.DataFrame(columns=['date', 'is_anomaly', 'reason'])
    
    # Compute price change magnitude
    price_change = df[price_col].pct_change().abs()
    
    # Compute volume z-score
    volume_z = compute_rolling_zscore(
        np.log1p(df[volume_col]),  # Log transform for normality
        window=window
    )
    
    # Compute price change z-score
    price_z = compute_rolling_zscore(price_change, window=window)
    
    # Flag divergence: high volume with low price change, or vice versa
    high_vol_low_price = (volume_z > z_threshold) & (price_z < -z_threshold)
    low_vol_high_price = (volume_z < -z_threshold) & (price_z > z_threshold)
    
    is_anomaly = high_vol_low_price | low_vol_high_price
    
    # Build results
    results = pd.DataFrame({
        'volume_z_score': volume_z,
        'price_change_z_score': price_z,
        'is_anomaly': is_anomaly
    })
    
    # Add reasons
    results['reason'] = None
    results.loc[high_vol_low_price, 'reason'] = (
        "High volume with low price movement (unusual divergence)"
    )
    results.loc[low_vol_high_price, 'reason'] = (
        "Low volume with high price movement (unusual divergence)"
    )
    
    # Add date
    if 'date' in df.columns:
        results['date'] = df['date'].values
    elif isinstance(df.index, pd.DatetimeIndex):
        results['date'] = df.index
    else:
        results['date'] = df.index
    
    n_anomalies = is_anomaly.sum()
    logger.info(f"Detected {n_anomalies} volume-price divergence anomalies")
    
    return results[['date', 'is_anomaly', 'reason', 'volume_z_score', 'price_change_z_score']]


def detect_anomalies(
    metrics_df: pd.DataFrame,
    z_threshold: float = DEFAULT_Z_THRESHOLD,
    window: int = 30
) -> pd.DataFrame:
    """Comprehensive anomaly detection across multiple metrics.
    
    Args:
        metrics_df: DataFrame with computed metrics (must include 'daily_return')
        z_threshold: Z-score threshold for flagging anomalies
        window: Rolling window size for z-score calculation
        
    Returns:
        DataFrame with all detected anomalies and their reasons
    """
    all_anomalies = []
    
    # Detect volatility spikes
    if 'daily_return' in metrics_df.columns:
        vol_anomalies = detect_volatility_spikes(
            metrics_df['daily_return'],
            z_threshold=z_threshold,
            window=window
        )
        vol_anomalies['anomaly_type'] = 'volatility_spike'
        all_anomalies.append(vol_anomalies[vol_anomalies['is_anomaly']])
    
    # Detect volume divergence (if original data available)
    # This would require the original df, so we'll skip it here
    # Users can call detect_volume_divergence separately
    
    if all_anomalies:
        combined = pd.concat(all_anomalies, ignore_index=True)
        combined = combined.sort_values('date')
        logger.info(f"Total anomalies detected: {len(combined)}")
        return combined
    else:
        return pd.DataFrame(columns=['date', 'anomaly_type', 'is_anomaly', 'reason'])

