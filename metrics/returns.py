"""Return metrics computation."""

import pandas as pd
import numpy as np
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def compute_daily_returns(df: pd.DataFrame, price_col: str = 'close') -> pd.Series:
    """Compute daily returns (percentage change).
    
    Args:
        df: DataFrame with price data
        price_col: Column name containing price data (default: 'close')
        
    Returns:
        Series with daily returns as decimal (e.g., 0.02 for 2%)
    """
    if price_col not in df.columns:
        raise ValueError(f"Column '{price_col}' not found in DataFrame")
    
    returns = df[price_col].pct_change()
    logger.debug(f"Computed daily returns for {len(returns)} periods")
    return returns


def compute_cumulative_returns(df: pd.DataFrame, price_col: str = 'close') -> pd.Series:
    """Compute cumulative returns from the first date.
    
    Args:
        df: DataFrame with price data
        price_col: Column name containing price data (default: 'close')
        
    Returns:
        Series with cumulative returns as decimal
    """
    if price_col not in df.columns:
        raise ValueError(f"Column '{price_col}' not found in DataFrame")
    
    # Get first price
    first_price = df[price_col].iloc[0]
    if pd.isna(first_price) or first_price == 0:
        raise ValueError(f"Invalid first price: {first_price}")
    
    # Compute cumulative returns
    cumulative = (df[price_col] / first_price) - 1.0
    logger.debug(f"Computed cumulative returns for {len(cumulative)} periods")
    return cumulative

