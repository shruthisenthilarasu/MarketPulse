"""Orchestrator for computing all financial metrics."""

import pandas as pd
from typing import Dict, Any
import logging

from .returns import compute_daily_returns, compute_cumulative_returns
from .volatility import compute_rolling_volatility
from .drawdowns import compute_drawdowns
from .volume import compute_volume_adjusted_movement

logger = logging.getLogger(__name__)


def compute_all_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Compute all financial metrics and combine into a single DataFrame.
    
    This function orchestrates the computation of:
    - Daily returns
    - Cumulative returns
    - Rolling volatility (7d, 30d, 90d)
    - Drawdowns
    - Volume-adjusted price movement
    
    Args:
        df: DataFrame with normalized stock data (must include date, close, volume)
        
    Returns:
        DataFrame with all computed metrics, indexed by date
    """
    if df.empty:
        raise ValueError("Input DataFrame is empty")
    
    required_cols = ['date', 'close', 'volume']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Start with date and price columns
    metrics_df = df[['date', 'close', 'volume']].copy()
    
    # Set date as index for time series operations
    metrics_df = metrics_df.set_index('date').sort_index()
    
    # Compute returns
    logger.info("Computing daily returns...")
    metrics_df['daily_return'] = compute_daily_returns(metrics_df, price_col='close')
    
    logger.info("Computing cumulative returns...")
    metrics_df['cumulative_return'] = compute_cumulative_returns(metrics_df, price_col='close')
    
    # Compute rolling volatility
    logger.info("Computing rolling volatility...")
    volatility_df = compute_rolling_volatility(metrics_df['daily_return'])
    metrics_df = pd.concat([metrics_df, volatility_df], axis=1)
    
    # Compute drawdowns
    logger.info("Computing drawdowns...")
    # Need to reset index temporarily for drawdown computation
    temp_df = metrics_df.reset_index()
    metrics_df['drawdown'] = compute_drawdowns(temp_df, price_col='close').values
    
    # Compute volume-adjusted movement
    logger.info("Computing volume-adjusted movement...")
    temp_df = metrics_df.reset_index()
    metrics_df['volume_adjusted_movement'] = compute_volume_adjusted_movement(
        temp_df, price_col='close', volume_col='volume'
    ).values
    
    # Reset index to have date as a column
    metrics_df = metrics_df.reset_index()
    
    logger.info(f"Computed all metrics for {len(metrics_df)} periods")
    
    return metrics_df

