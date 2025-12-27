"""Anomaly detection module for MarketPulse.

This module provides statistical anomaly detection for stock market data,
including volatility spikes and volume-price divergence.
"""

from .detector import detect_anomalies, detect_volatility_spikes, detect_volume_divergence

__all__ = [
    'detect_anomalies',
    'detect_volatility_spikes',
    'detect_volume_divergence',
]

