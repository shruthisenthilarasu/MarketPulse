"""Volume-adjusted metrics computation."""

import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


def compute_volume_adjusted_movement(
    df: pd.DataFrame,
    price_col: str = 'close',
    volume_col: str = 'volume'
) -> pd.Series:
    """Compute volume-adjusted price movement.
    
    This metric combines price change magnitude with volume to identify
    significant moves. Formula: abs(price_change) * log(volume).
    
    Args:
        df: DataFrame with price and volume data
        price_col: Column name containing price data (default: 'close')
        volume_col: Column name containing volume data (default: 'volume')
        
    Returns:
        Series with volume-adjusted movement values
    """
    if price_col not in df.columns:
        raise ValueError(f"Column '{price_col}' not found in DataFrame")
    if volume_col not in df.columns:
        raise ValueError(f"Column '{volume_col}' not found in DataFrame")
    
    # Compute absolute price change
    price_change = df[price_col].diff().abs()
    
    # Use log of volume to normalize (add 1 to avoid log(0))
    log_volume = np.log1p(df[volume_col])
    
    # Combine: movement = abs(price_change) * log(volume)
    movement = price_change * log_volume
    
    logger.debug(f"Computed volume-adjusted movement for {len(movement)} periods")
    return movement

