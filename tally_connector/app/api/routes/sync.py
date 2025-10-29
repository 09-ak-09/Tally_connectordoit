"""Synchronization API routes"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, Optional
from app.core.sync_engine import sync_engine, SyncStatus
from app.utils.logger import logger

router = APIRouter()


class SyncRequest(BaseModel):
    """Sync request model"""
    mode: str = "full"  # full or incremental
    from_date: Optional[str] = "auto"
    to_date: Optional[str] = "auto"
    truncate_tables: bool = False


@router.post("/full")
async def perform_full_sync(
    request: SyncRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """Perform full synchronization"""
    try:
        # Check if sync is already running
        if sync_engine.status == SyncStatus.RUNNING:
            raise HTTPException(
                status_code=409,
                detail="Synchronization is already in progress"
            )
        
        # Start sync in background
        background_tasks.add_task(
            sync_engine.perform_full_sync,
            from_date=request.from_date,
            to_date=request.to_date,
            truncate_tables=request.truncate_tables
        )
        
        return {
            "message": "Full synchronization started",
            "status": "running",
            "from_date": request.from_date,
            "to_date": request.to_date,
            "truncate_tables": request.truncate_tables
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start full sync: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/incremental")
async def perform_incremental_sync(
    request: SyncRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """Perform incremental synchronization"""
    try:
        # Check if sync is already running
        if sync_engine.status == SyncStatus.RUNNING:
            raise HTTPException(
                status_code=409,
                detail="Synchronization is already in progress"
            )
        
        # Start sync in background
        background_tasks.add_task(
            sync_engine.perform_incremental_sync,
            from_date=request.from_date,
            to_date=request.to_date
        )
        
        return {
            "message": "Incremental synchronization started",
            "status": "running",
            "from_date": request.from_date,
            "to_date": request.to_date
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start incremental sync: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_sync_status() -> Dict[str, Any]:
    """Get current synchronization status"""
    try:
        return sync_engine.get_status()
    except Exception as e:
        logger.error(f"Failed to get sync status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cancel")
async def cancel_sync() -> Dict[str, Any]:
    """Cancel current synchronization"""
    try:
        if sync_engine.status != SyncStatus.RUNNING:
            raise HTTPException(
                status_code=400,
                detail="No synchronization is currently running"
            )
        
        sync_engine.cancel_sync()
        
        return {
            "message": "Synchronization cancellation requested",
            "status": "cancelling"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel sync: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync-now")
async def sync_now(background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Perform synchronization based on configured mode"""
    try:
        # Check if sync is already running
        if sync_engine.status == SyncStatus.RUNNING:
            raise HTTPException(
                status_code=409,
                detail="Synchronization is already in progress"
            )
        
        # Get sync mode from settings
        from app.config import settings
        mode = settings.sync.mode
        
        if mode == "incremental":
            background_tasks.add_task(
                sync_engine.perform_incremental_sync,
                from_date=settings.sync.from_date,
                to_date=settings.sync.to_date
            )
        else:
            background_tasks.add_task(
                sync_engine.perform_full_sync,
                from_date=settings.sync.from_date,
                to_date=settings.sync.to_date,
                truncate_tables=settings.sync.truncate_on_full_sync
            )
        
        return {
            "message": f"{mode.capitalize()} synchronization started",
            "mode": mode,
            "status": "running"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start sync: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))