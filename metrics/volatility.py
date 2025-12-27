"""Volatility metrics computation."""

import pandas as pd
import numpy as np
from typing import List
import logging

logger = logging.getLogger(__name__)

# Standard rolling window periods (in days)
ROLLING_WINDOWS = [7, 30, 90]


def compute_rolling_volatility(
    returns: pd.Series,
    windows: List[int] = None
) -> pd.DataFrame:
    """Compute rolling volatility (standard deviation of returns).
    
    Args:
        returns: Series of daily returns
        windows: List of window sizes in days (default: [7, 30, 90])
        
    Returns:
        DataFrame with columns for each rolling window volatility
    """
    if windows is None:
        windows = ROLLING_WINDOWS
    
    if returns.empty:
        raise ValueError("Returns series is empty")
    
    result = pd.DataFrame(index=returns.index)
    
    for window in windows:
        # Annualize volatility: std * sqrt(252 trading days)
        rolling_std = returns.rolling(window=window, min_periods=1).std()
        annualized_vol = rolling_std * np.sqrt(252)
        
        col_name = f'volatility_{window}d'
        result[col_name] = annualized_vol
        
        logger.debug(f"Computed {col_name} for {len(result)} periods")
    
    return result

