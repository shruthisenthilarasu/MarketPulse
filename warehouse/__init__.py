"""Data warehouse module for MarketPulse.

This module handles loading data into DuckDB and managing schemas.
"""

from .db import (
    create_warehouse,
    load_data_to_warehouse,
    query_warehouse,
    get_table_schema,
)

__all__ = [
    'create_warehouse',
    'load_data_to_warehouse',
    'query_warehouse',
    'get_table_schema',
]

