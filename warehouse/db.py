"""DuckDB warehouse management."""

import duckdb
import pandas as pd
from pathlib import Path
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class Warehouse:
    """DuckDB warehouse manager."""
    
    def __init__(self, db_path: str = 'marketpulse.duckdb'):
        """Initialize warehouse connection.
        
        Args:
            db_path: Path to DuckDB database file
        """
        self.db_path = Path(db_path)
        self.conn = duckdb.connect(str(self.db_path))
        logger.info(f"Connected to warehouse at {db_path}")
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Closed warehouse connection")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False


def create_warehouse(db_path: str = 'marketpulse.duckdb') -> Warehouse:
    """Create a new warehouse instance.
    
    Args:
        db_path: Path to DuckDB database file
        
    Returns:
        Warehouse instance
    """
    return Warehouse(db_path)


def load_data_to_warehouse(
    warehouse: Warehouse,
    table_name: str,
    df: pd.DataFrame,
    if_exists: str = 'replace'
) -> None:
    """Load a DataFrame into the warehouse.
    
    Args:
        warehouse: Warehouse instance
        table_name: Name of the table to create/update
        df: DataFrame to load
        if_exists: What to do if table exists ('replace', 'append', 'fail')
    """
    if if_exists == 'replace':
        warehouse.conn.execute(f"DROP TABLE IF EXISTS {table_name}")
    elif if_exists == 'fail':
        # Check if table exists
        result = warehouse.conn.execute(
            f"SELECT COUNT(*) FROM information_schema.tables WHERE table_name = '{table_name}'"
        ).fetchone()
        if result and result[0] > 0:
            raise ValueError(f"Table '{table_name}' already exists and if_exists='fail'")
    
    # Register DataFrame as a temporary view
    temp_view = f"_{table_name}_temp"
    warehouse.conn.register(temp_view, df)
    
    # Create table from temporary view
    if if_exists == 'append':
        warehouse.conn.execute(
            f"INSERT INTO {table_name} SELECT * FROM {temp_view}"
        )
    else:
        warehouse.conn.execute(
            f"CREATE TABLE {table_name} AS SELECT * FROM {temp_view}"
        )
    
    # Clean up temporary view (DuckDB views are session-scoped, but we'll drop it explicitly)
    try:
        warehouse.conn.execute(f"DROP VIEW IF EXISTS {temp_view}")
    except:
        # View may have been automatically cleaned up, ignore error
        pass
    
    # Get row count
    result = warehouse.conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()
    n_rows = result[0] if result else 0
    
    logger.info(f"Loaded {n_rows} rows into table '{table_name}'")


def query_warehouse(warehouse: Warehouse, query: str) -> pd.DataFrame:
    """Execute a SQL query and return results as DataFrame.
    
    Args:
        warehouse: Warehouse instance
        query: SQL query string
        
    Returns:
        DataFrame with query results
    """
    try:
        result = warehouse.conn.execute(query).df()
        logger.debug(f"Executed query, returned {len(result)} rows")
        return result
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise


def get_table_schema(warehouse: Warehouse, table_name: str) -> pd.DataFrame:
    """Get schema information for a table.
    
    Args:
        warehouse: Warehouse instance
        table_name: Name of the table
        
    Returns:
        DataFrame with column information
    """
    query = f"DESCRIBE {table_name}"
    return query_warehouse(warehouse, query)

