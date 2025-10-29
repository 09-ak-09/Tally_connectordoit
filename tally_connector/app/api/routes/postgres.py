"""PostgreSQL API routes"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
from app.core.postgres_client import PostgresClient
from app.core.sync_engine import sync_engine
from app.utils.logger import logger

router = APIRouter()


@router.get("/test-connection")
async def test_postgres_connection() -> Dict[str, Any]:
    """Test connection to PostgreSQL database"""
    try:
        result = await sync_engine.postgres_client.test_connection()
        return result
    except Exception as e:
        logger.error(f"Failed to test PostgreSQL connection: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/schema-status")
async def get_schema_status() -> Dict[str, Any]:
    """Check if schema exists and get table information"""
    try:
        client = sync_engine.postgres_client
        
        # Check if schema exists
        schema_exists = await client.execute_query(
            "SELECT EXISTS(SELECT 1 FROM information_schema.schemata WHERE schema_name = $1)",
            (client.config.schema,)
        )
        
        if not schema_exists or not schema_exists[0].get('exists'):
            return {
                "schema_exists": False,
                "schema_name": client.config.schema,
                "tables": []
            }
        
        # Get list of tables
        tables_query = """
            SELECT table_name, 
                   (SELECT COUNT(*) FROM information_schema.columns 
                    WHERE table_schema = t.table_schema 
                    AND table_name = t.table_name) as column_count
            FROM information_schema.tables t
            WHERE table_schema = $1
            ORDER BY table_name
        """
        tables = await client.execute_query(tables_query, (client.config.schema,))
        
        return {
            "schema_exists": True,
            "schema_name": client.config.schema,
            "table_count": len(tables),
            "tables": tables
        }
    except Exception as e:
        logger.error(f"Failed to get schema status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create-schema")
async def create_schema() -> Dict[str, Any]:
    """Create database schema if it doesn't exist"""
    try:
        client = sync_engine.postgres_client
        created = await client.create_schema_if_not_exists()
        
        return {
            "success": True,
            "created": created,
            "schema_name": client.config.schema,
            "message": "Schema created successfully" if created else "Schema already exists"
        }
    except Exception as e:
        logger.error(f"Failed to create schema: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/last-sync-info")
async def get_last_sync_info() -> Dict[str, Any]:
    """Get information about last synchronization"""
    try:
        client = sync_engine.postgres_client
        
        # Check if config table exists
        config_exists = await client.table_exists("config")
        if not config_exists:
            return {
                "has_sync_info": False,
                "message": "No synchronization information found"
            }
        
        # Get config values
        query = f"SELECT name, value FROM {client.config.schema}.config"
        config_rows = await client.execute_query(query)
        
        config_dict = {row['name']: row['value'] for row in config_rows}
        
        return {
            "has_sync_info": True,
            "last_sync": config_dict.get("Update Timestamp"),
            "company": config_dict.get("Company Name"),
            "period_from": config_dict.get("Period From"),
            "period_to": config_dict.get("Period To"),
            "alter_id_master": int(config_dict.get("Last AlterID Master", 0)),
            "alter_id_transaction": int(config_dict.get("Last AlterID Transaction", 0))
        }
    except Exception as e:
        logger.error(f"Failed to get last sync info: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))