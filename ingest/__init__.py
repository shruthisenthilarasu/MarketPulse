"""Data ingestion module for MarketPulse.

This module handles loading and normalizing raw stock market data.
"""

from .loader import load_historical_data, normalize_data

__all__ = ['load_historical_data', 'normalize_data']

