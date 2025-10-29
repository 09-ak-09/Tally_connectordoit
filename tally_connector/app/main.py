"""Main FastAPI application"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
from app.config import settings
from app.core.sync_engine import sync_engine
from app.utils.logger import logger
from app.api.routes import tally, postgres, sync, config


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Tally PostgreSQL Connector...")
    try:
        await sync_engine.initialize()
        logger.info("Application started successfully")
    except Exception as e:
        logger.error(f"Failed to start application: {str(e)}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Tally PostgreSQL Connector...")
    try:
        await sync_engine.shutdown()
        logger.info("Application shut down successfully")
    except Exception as e:
        logger.error(f"Error during shutdown: {str(e)}")


# Create FastAPI app
app = FastAPI(
    title=settings.app.app_name,
    version=settings.app.version,
    lifespan=lifespan,
    docs_url=f"{settings.app.api_prefix}/docs",
    redoc_url=f"{settings.app.api_prefix}/redoc",
    openapi_url=f"{settings.app.api_prefix}/openapi.json"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.app.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(
    tally.router,
    prefix=f"{settings.app.api_prefix}/tally",
    tags=["Tally"]
)
app.include_router(
    postgres.router,
    prefix=f"{settings.app.api_prefix}/postgres",
    tags=["PostgreSQL"]
)
app.include_router(
    sync.router,
    prefix=f"{settings.app.api_prefix}/sync",
    tags=["Synchronization"]
)
app.include_router(
    config.router,
    prefix=f"{settings.app.api_prefix}/config",
    tags=["Configuration"]
)


@app.get(f"{settings.app.api_prefix}/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app": settings.app.app_name,
        "version": settings.app.version,
        "sync_status": sync_engine.get_status()
    }


@app.get(f"{settings.app.api_prefix}/")
async def root():
    """Root endpoint"""
    return {
        "app": settings.app.app_name,
        "version": settings.app.version,
        "description": "Tally to PostgreSQL data synchronization connector",
        "docs": f"{settings.app.api_prefix}/docs",
        "health": f"{settings.app.api_prefix}/health"
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8010,
        reload=settings.app.debug,
        log_level=settings.app.log_level.lower()
    )