"""Tally API routes"""

from fastapi import APIRouter, HTTPException
from typing import Dict, List, Any
from app.core.tally_client import TallyClient
from app.utils.logger import logger

router = APIRouter()


@router.get("/test-connection")
async def test_tally_connection() -> Dict[str, Any]:
    """Test connection to Tally XML server"""
    try:
        client = TallyClient()
        result = await client.test_connection()
        return result
    except Exception as e:
        logger.error(f"Failed to test Tally connection: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/companies")
async def get_companies() -> List[str]:
    """Get list of available companies in Tally"""
    try:
        client = TallyClient()
        companies = await client.get_companies()
        return companies
    except Exception as e:
        logger.error(f"Failed to get companies: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/company-info")
async def get_company_info() -> Dict[str, Any]:
    """Get current company information"""
    try:
        client = TallyClient()
        info = await client.get_current_company_info()
        if not info:
            raise HTTPException(status_code=404, detail="No active company found")
        return info
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get company info: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alter-ids")
async def get_alter_ids() -> Dict[str, int]:
    """Get current AlterID values"""
    try:
        client = TallyClient()
        alter_ids = await client.get_alter_ids()
        return alter_ids
    except Exception as e:
        logger.error(f"Failed to get AlterIDs: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))