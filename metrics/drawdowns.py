"""Drawdown metrics computation."""

import pandas as pd
import numpy as np
from typing import Tuple
import logging

logger = logging.getLogger(__name__)


def compute_drawdowns(df: pd.DataFrame, price_col: str = 'close') -> pd.Series:
    """Compute drawdowns (peak-to-trough decline).
    
    Drawdown is calculated as the percentage decline from the running maximum.
    Negative values indicate drawdowns, zero indicates at or above peak.
    
    Args:
        df: DataFrame with price data
        price_col: Column name containing price data (default: 'close')
        
    Returns:
        Series with drawdown percentages as decimal (negative values)
    """
    if price_col not in df.columns:
        raise ValueError(f"Column '{price_col}' not found in DataFrame")
    
    prices = df[price_col]
    
    # Compute running maximum (peak)
    running_max = prices.expanding().max()
    
    # Compute drawdown: (current_price / peak_price) - 1
    drawdowns = (prices / running_max) - 1.0
    
    logger.debug(f"Computed drawdowns for {len(drawdowns)} periods")
    return drawdowns


def compute_max_drawdown(df: pd.DataFrame, price_col: str = 'close') -> Tuple[float, pd.Timestamp, pd.Timestamp]:
    """Compute maximum drawdown and its start/end dates.
    
    Args:
        df: DataFrame with price data
        price_col: Column name containing price data (default: 'close')
        
    Returns:
        Tuple of (max_drawdown, peak_date, trough_date)
        max_drawdown is negative (e.g., -0.15 for 15% decline)
    """
    if price_col not in df.columns:
        raise ValueError(f"Column '{price_col}' not found in DataFrame")
    
    drawdowns = compute_drawdowns(df, price_col)
    
    # Find maximum drawdown (most negative value)
    max_dd = drawdowns.min()
    
    # Find the trough date (when max drawdown occurred)
    trough_idx = drawdowns.idxmin()
    trough_date = df.loc[trough_idx, 'date'] if 'date' in df.columns else trough_idx
    
    # Find the peak date (running max before the trough)
    prices = df[price_col]
    running_max = prices.expanding().max()
    
    # Find peak: the date where price equals running max just before trough
    if isinstance(trough_idx, (pd.Timestamp, pd.DatetimeIndex)):
        # For datetime index, find the position
        trough_pos = df.index.get_loc(trough_idx)
        if trough_pos > 0:
            peak_idx = prices.iloc[:trough_pos].idxmax()
        else:
            peak_idx = prices.idxmax()
    else:
        # For integer index
        if isinstance(df.index, pd.RangeIndex):
            trough_pos = trough_idx
        else:
            trough_pos = df.index.get_loc(trough_idx)
        if trough_pos > 0:
            peak_idx = prices.iloc[:trough_pos].idxmax()
        else:
            peak_idx = prices.idxmax()
    
    peak_date = df.loc[peak_idx, 'date'] if 'date' in df.columns else peak_idx
    
    logger.info(
        f"Max drawdown: {max_dd:.2%}, "
        f"Peak: {peak_date}, Trough: {trough_date}"
    )
    
    return max_dd, peak_date, trough_date

