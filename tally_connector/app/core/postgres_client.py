"""PostgreSQL Database Client"""

from typing import Dict, List, Any, Optional
import asyncpg
import asyncio
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, AsyncEngine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text, MetaData
import psycopg2
from io import StringIO
import csv
from app.utils.logger import logger
from app.config import settings


class PostgresClient:
    """Client for PostgreSQL database operations"""
    
    def __init__(self):
        self.config = settings.postgres
        self.engine: Optional[AsyncEngine] = None
        self.async_session_maker = None
        self.pool: Optional[asyncpg.Pool] = None
        
    async def initialize(self):
        """Initialize database connection pool"""
        try:
            # Create SQLAlchemy async engine
            self.engine = create_async_engine(
                self.config.database_url,
                echo=False,
                pool_size=self.config.pool_size,
                max_overflow=self.config.max_overflow,
                pool_pre_ping=True
            )
            
            # Create async session maker
            self.async_session_maker = sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # Create asyncpg pool for bulk operations
            self.pool = await asyncpg.create_pool(
                host=self.config.host,
                port=self.config.port,
                database=self.config.database,
                user=self.config.username,
                password=self.config.password,
                min_size=2,
                max_size=10,
                command_timeout=60
            )
            
            logger.info("PostgreSQL connection pool initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize PostgreSQL connection: {str(e)}")
            raise
    
    async def close(self):
        """Close database connections"""
        try:
            if self.pool:
                await self.pool.close()
            if self.engine:
                await self.engine.dispose()
            logger.info("PostgreSQL connections closed")
        except Exception as e:
            logger.error(f"Error closing PostgreSQL connections: {str(e)}")
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test database connection"""
        try:
            async with self.pool.acquire() as conn:
                version = await conn.fetchval("SELECT version()")
                return {
                    "connected": True,
                    "host": self.config.host,
                    "port": self.config.port,
                    "database": self.config.database,
                    "version": version,
                    "message": "Successfully connected to PostgreSQL"
                }
        except Exception as e:
            return {
                "connected": False,
                "host": self.config.host,
                "port": self.config.port,
                "database": self.config.database,
                "error": str(e)
            }
    
    async def execute_query(self, query: str, params: Optional[tuple] = None) -> List[Dict]:
        """Execute a SELECT query and return results"""
        async with self.pool.acquire() as conn:
            try:
                if params:
                    rows = await conn.fetch(query, *params)
                else:
                    rows = await conn.fetch(query)
                return [dict(row) for row in rows]
            except Exception as e:
                logger.error(f"Error executing query: {str(e)}")
                raise
    
    async def execute_non_query(self, query: str, params: Optional[tuple] = None) -> int:
        """Execute INSERT/UPDATE/DELETE query"""
        async with self.pool.acquire() as conn:
            try:
                if params:
                    result = await conn.execute(query, *params)
                else:
                    result = await conn.execute(query)
                # Extract affected rows count
                if result:
                    count = int(result.split()[-1]) if result.split()[-1].isdigit() else 0
                    return count
                return 0
            except Exception as e:
                logger.error(f"Error executing non-query: {str(e)}")
                raise
    
    async def execute_many(self, query: str, params_list: List[tuple]) -> int:
        """Execute multiple INSERT/UPDATE queries"""
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                try:
                    await conn.executemany(query, params_list)
                    return len(params_list)
                except Exception as e:
                    logger.error(f"Error executing batch query: {str(e)}")
                    raise
    
    async def create_schema_if_not_exists(self) -> bool:
        """Create schema if it doesn't exist"""
        try:
            schema_name = self.config.schema
            async with self.pool.acquire() as conn:
                # Check if schema exists
                exists = await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM information_schema.schemata WHERE schema_name = $1)",
                    schema_name
                )
                
                if not exists:
                    await conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"')
                    logger.info(f"Created schema: {schema_name}")
                    return True
                return False
        except Exception as e:
            logger.error(f"Error creating schema: {str(e)}")
            raise
    
    async def create_tables(self, sql_script: str) -> bool:
        """Create tables from SQL script"""
        try:
            async with self.pool.acquire() as conn:
                async with conn.transaction():
                    # Set search path
                    await conn.execute(f'SET search_path TO {self.config.schema}')
                    # Execute the SQL script
                    await conn.execute(sql_script)
                    logger.info("Database tables created successfully")
                    return True
        except Exception as e:
            logger.error(f"Error creating tables: {str(e)}")
            raise
    
    async def truncate_table(self, table_name: str) -> bool:
        """Truncate a table"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(f'TRUNCATE TABLE {self.config.schema}.{table_name} CASCADE')
                logger.info(f"Truncated table: {table_name}")
                return True
        except Exception as e:
            logger.error(f"Error truncating table {table_name}: {str(e)}")
            raise
    
    async def bulk_insert_csv(self, table_name: str, csv_data: str, columns: Optional[List[str]] = None) -> int:
        """Bulk insert data using COPY command"""
        try:
            # Auto-generate column names if not provided
            if columns is None:
                # Get actual column names from the table
                columns = await self.get_table_columns(table_name)
                # Remove id, company_name, and sync_timestamp columns that we add automatically
                columns = [col for col in columns if col not in ['id', 'company_name', 'sync_timestamp']]
            
            # Use synchronous connection for COPY operation
            conn = psycopg2.connect(
                host=self.config.host,
                port=self.config.port,
                database=self.config.database,
                user=self.config.username,
                password=self.config.password
            )
            
            try:
                cursor = conn.cursor()
                
                # Create StringIO object from CSV data
                csv_buffer = StringIO(csv_data)
                
                # Prepare COPY command
                copy_cmd = f"""
                    COPY {self.config.schema}.{table_name} ({','.join(columns)})
                    FROM STDIN WITH (FORMAT CSV, HEADER FALSE, NULL '', ENCODING 'UTF8')
                """
                
                # Execute COPY
                cursor.copy_expert(copy_cmd, csv_buffer)
                row_count = cursor.rowcount
                
                conn.commit()
                logger.info(f"Bulk inserted {row_count} rows into {table_name}")
                return row_count
                
            finally:
                cursor.close()
                conn.close()
                
        except Exception as e:
            logger.error(f"Error bulk inserting into {table_name}: {str(e)}")
            raise
    
    async def bulk_insert_json(self, table_name: str, data: List[Dict], columns: List[str]) -> int:
        """Bulk insert JSON data"""
        try:
            if not data:
                return 0
            
            # Prepare values for insertion
            values = []
            for row in data:
                row_values = tuple(row.get(col) for col in columns)
                values.append(row_values)
            
            # Create placeholders
            placeholders = ','.join([f'${i+1}' for i in range(len(columns))])
            
            # Prepare INSERT query
            query = f"""
                INSERT INTO {self.config.schema}.{table_name} ({','.join(columns)})
                VALUES ({placeholders})
            """
            
            # Execute batch insert
            async with self.pool.acquire() as conn:
                async with conn.transaction():
                    await conn.executemany(query, values)
                    
            logger.info(f"Bulk inserted {len(values)} rows into {table_name}")
            return len(values)
            
        except Exception as e:
            logger.error(f"Error bulk inserting JSON into {table_name}: {str(e)}")
            raise
    
    async def get_last_alter_ids(self) -> Dict[str, int]:
        """Get last AlterID values from config table"""
        try:
            query = f"""
                SELECT name, value 
                FROM {self.config.schema}.config 
                WHERE name IN ('Last AlterID Master', 'Last AlterID Transaction')
            """
            rows = await self.execute_query(query)
            
            result = {"master": 0, "transaction": 0}
            for row in rows:
                if row['name'] == 'Last AlterID Master':
                    result['master'] = int(row['value']) if row['value'] else 0
                elif row['name'] == 'Last AlterID Transaction':
                    result['transaction'] = int(row['value']) if row['value'] else 0
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting last AlterIDs: {str(e)}")
            return {"master": 0, "transaction": 0}
    
    async def update_config(self, name: str, value: str) -> bool:
        """Update or insert config value"""
        try:
            query = f"""
                INSERT INTO {self.config.schema}.config (name, value)
                VALUES ($1, $2)
                ON CONFLICT (name) DO UPDATE SET value = $2
            """
            await self.execute_non_query(query, (name, value))
            return True
        except Exception as e:
            logger.error(f"Error updating config: {str(e)}")
            raise
    
    async def get_table_columns(self, table_name: str) -> List[str]:
        """Get column names for a table"""
        try:
            query = """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = $1 AND table_name = $2
                ORDER BY ordinal_position
            """
            rows = await self.execute_query(query, (self.config.schema, table_name))
            return [row['column_name'] for row in rows]
        except Exception as e:
            logger.error(f"Error getting columns for {table_name}: {str(e)}")
            raise
    
    async def table_exists(self, table_name: str) -> bool:
        """Check if table exists"""
        try:
            query = """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = $1 AND table_name = $2
                )
            """
            async with self.pool.acquire() as conn:
                exists = await conn.fetchval(query, self.config.schema, table_name)
                return exists
        except Exception as e:
            logger.error(f"Error checking table existence: {str(e)}")
            return False
    
    async def create_table_from_csv(self, table_name: str, csv_data: str, company_name: str = None, table_definition=None) -> bool:
        """Dynamically create company-specific table based on CSV data structure"""
        try:
            # Use the provided table_name as-is (it's already company-specific from sync_engine)
            company_specific_table = table_name
            
            lines = csv_data.strip().split('\n')
            if not lines:
                return False
            
            # Analyze ALL lines to get the most accurate field count distribution
            all_field_counts = []
            for line in lines:
                if line.strip():
                    count = len(line.split('","'))
                    all_field_counts.append(count)
            
            if not all_field_counts:
                return False
            
            # Use the most common field count (mode) instead of min/max
            from collections import Counter
            field_count_distribution = Counter(all_field_counts)
            most_common_count = field_count_distribution.most_common(1)[0][0]
            
            logger.info(f"Field count analysis: min={min(all_field_counts)}, max={max(all_field_counts)}, most_common={most_common_count}")
            
            # Generate column names and types
            columns = []
            if table_definition and table_definition.fields:
                # Use predefined column names from table definition
                for i, field_def in enumerate(table_definition.fields):
                    if i < most_common_count:
                        col_name = field_def.name
                        # Map field types to PostgreSQL types
                        if field_def.type.value in ['amount', 'quantity', 'rate']:
                            col_type = "DECIMAL(15,2)"
                        elif field_def.type.value == 'number':
                            col_type = "BIGINT"
                        elif field_def.type.value == 'logical':
                            col_type = "BOOLEAN"
                        elif field_def.type.value == 'date':
                            col_type = "DATE"
                        else:
                            col_type = "TEXT"
                        columns.append(f"{col_name} {col_type}")
                
                # If CSV has more fields than defined, add generic fields for the extra data
                for i in range(len(table_definition.fields), most_common_count):
                    col_name = f"field_{i+1}"
                    col_type = "TEXT"
                    columns.append(f"{col_name} {col_type}")
            else:
                # Fallback to generic field names if no table definition
                for i in range(most_common_count):
                    col_name = f"field_{i+1}"
                    col_type = "TEXT"
                    columns.append(f"{col_name} {col_type}")
            
            # Create company-specific table
            create_sql = f"""
                CREATE TABLE IF NOT EXISTS {company_specific_table} (
                    id SERIAL PRIMARY KEY,
                    company_name TEXT DEFAULT '{company_name or 'Unknown'}',
                    sync_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    {', '.join(columns)}
                )
            """
            
            await self.execute_non_query(create_sql)
            logger.info(f"Created table {company_specific_table} with {most_common_count} fields for company: {company_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating table from CSV: {str(e)}")
            return False
    
    @asynccontextmanager
    async def transaction(self):
        """Context manager for database transactions"""
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                yield conn