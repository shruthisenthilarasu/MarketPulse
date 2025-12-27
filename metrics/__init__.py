"""Financial metrics computation module for MarketPulse.

This module provides functions to compute various financial metrics
including returns, volatility, drawdowns, and volume-adjusted metrics.
"""

from .returns import compute_daily_returns, compute_cumulative_returns
from .volatility import compute_rolling_volatility
from .drawdowns import compute_drawdowns, compute_max_drawdown
from .volume import compute_volume_adjusted_movement
from .compute import compute_all_metrics

__all__ = [
    'compute_daily_returns',
    'compute_cumulative_returns',
    'compute_rolling_volatility',
    'compute_drawdowns',
    'compute_max_drawdown',
    'compute_volume_adjusted_movement',
    'compute_all_metrics',
]

