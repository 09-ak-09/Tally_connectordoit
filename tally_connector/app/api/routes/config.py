"""Configuration API routes"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from app.config import settings
from app.utils.logger import logger
import yaml
from pathlib import Path

router = APIRouter()


class ConfigUpdate(BaseModel):
    """Configuration update model"""
    tally: Optional[Dict[str, Any]] = None
    postgres: Optional[Dict[str, Any]] = None
    sync: Optional[Dict[str, Any]] = None
    app: Optional[Dict[str, Any]] = None


@router.get("/")
async def get_config() -> Dict[str, Any]:
    """Get current configuration"""
    try:
        return settings.to_dict()
    except Exception as e:
        logger.error(f"Failed to get configuration: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/")
async def update_config(config_update: ConfigUpdate) -> Dict[str, Any]:
    """Update configuration (in memory only)"""
    try:
        update_dict = config_update.dict(exclude_none=True)
        settings.update_from_dict(update_dict)
        
        return {
            "success": True,
            "message": "Configuration updated in memory",
            "config": settings.to_dict()
        }
    except Exception as e:
        logger.error(f"Failed to update configuration: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/save")
async def save_config(config_update: Optional[ConfigUpdate] = None) -> Dict[str, Any]:
    """Save configuration to file"""
    try:
        # Update config if provided
        if config_update:
            update_dict = config_update.dict(exclude_none=True)
            settings.update_from_dict(update_dict)
        
        # Prepare config for saving
        config_data = {
            "tally": {
                "host": settings.tally.host,
                "port": settings.tally.port,
                "company": settings.tally.company,
                "timeout": settings.tally.timeout
            },
            "postgres": {
                "host": settings.postgres.host,
                "port": settings.postgres.port,
                "database": settings.postgres.database,
                "username": settings.postgres.username,
                "password": settings.postgres.password,
                "schema": settings.postgres.schema,
                "ssl_mode": settings.postgres.ssl_mode
            },
            "sync": {
                "mode": settings.sync.mode,
                "batch_size": settings.sync.batch_size,
                "parallel_tables": settings.sync.parallel_tables,
                "from_date": settings.sync.from_date,
                "to_date": settings.sync.to_date,
                "truncate_on_full_sync": settings.sync.truncate_on_full_sync,
                "frequency_minutes": settings.sync.frequency_minutes
            },
            "app": {
                "debug": settings.app.debug,
                "log_level": settings.app.log_level,
                "auto_retry": settings.app.auto_retry,
                "max_retries": settings.app.max_retries,
                "create_schema": settings.app.create_schema
            }
        }
        
        # Save to YAML file
        config_path = Path("config.yaml")
        with open(config_path, 'w') as f:
            yaml.safe_dump(config_data, f, default_flow_style=False, sort_keys=False)
        
        return {
            "success": True,
            "message": "Configuration saved to config.yaml",
            "path": str(config_path.absolute())
        }
    except Exception as e:
        logger.error(f"Failed to save configuration: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/validate")
async def validate_config() -> Dict[str, Any]:
    """Validate current configuration"""
    try:
        errors = []
        warnings = []
        
        # Validate Tally configuration
        if not settings.tally.host:
            errors.append("Tally host is not configured")
        if settings.tally.port <= 0 or settings.tally.port > 65535:
            errors.append("Invalid Tally port number")
        
        # Validate PostgreSQL configuration
        if not settings.postgres.host:
            errors.append("PostgreSQL host is not configured")
        if settings.postgres.port <= 0 or settings.postgres.port > 65535:
            errors.append("Invalid PostgreSQL port number")
        if not settings.postgres.database:
            errors.append("PostgreSQL database name is not configured")
        if not settings.postgres.username:
            errors.append("PostgreSQL username is not configured")
        
        # Validate sync configuration
        if settings.sync.mode not in ["full", "incremental"]:
            errors.append("Invalid sync mode. Must be 'full' or 'incremental'")
        if settings.sync.batch_size <= 0:
            warnings.append("Batch size should be greater than 0")
        
        # Test connections
        from app.core.tally_client import TallyClient
        from app.core.sync_engine import sync_engine
        
        # Test Tally connection
        try:
            tally_client = TallyClient()
            tally_result = await tally_client.test_connection()
            if not tally_result.get("connected"):
                errors.append(f"Cannot connect to Tally: {tally_result.get('error')}")
        except Exception as e:
            errors.append(f"Tally connection error: {str(e)}")
        
        # Test PostgreSQL connection
        try:
            pg_result = await sync_engine.postgres_client.test_connection()
            if not pg_result.get("connected"):
                errors.append(f"Cannot connect to PostgreSQL: {pg_result.get('error')}")
        except Exception as e:
            errors.append(f"PostgreSQL connection error: {str(e)}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    except Exception as e:
        logger.error(f"Failed to validate configuration: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))