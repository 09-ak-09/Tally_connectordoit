"""Configuration management for Tally Connector"""

from typing import Optional, Dict, Any
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
import yaml
from pathlib import Path


class TallySettings(BaseSettings):
    """Tally connection settings"""
    host: str = Field(default="localhost", description="Tally server host")
    port: int = Field(default=9000, description="Tally XML server port")
    company: Optional[str] = Field(default="", description="Specific company name")
    timeout: int = Field(default=30, description="Request timeout in seconds")
    
    class Config:
        env_prefix = "TALLY_"


class PostgresSettings(BaseSettings):
    """PostgreSQL connection settings"""
    host: str = Field(default="localhost", description="PostgreSQL host")
    port: int = Field(default=5432, description="PostgreSQL port")
    database: str = Field(default="tally_db", description="Database name")
    username: str = Field(default="postgres", description="Username")
    password: str = Field(default="", description="Password")
    db_schema: str = Field(default="public", description="Database schema name", alias="schema")
    ssl_mode: str = Field(default="prefer", description="SSL mode")
    pool_size: int = Field(default=5, description="Connection pool size")
    max_overflow: int = Field(default=10, description="Max overflow connections")
    
    @property
    def database_url(self) -> str:
        """Generate database URL for SQLAlchemy"""
        return f"postgresql+asyncpg://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def sync_database_url(self) -> str:
        """Generate synchronous database URL"""
        return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def schema(self) -> str:
        """Alias for db_schema for backward compatibility"""
        return self.db_schema
    
    class Config:
        env_prefix = "POSTGRES_"
        populate_by_name = True


class SyncSettings(BaseSettings):
    """Synchronization settings"""
    mode: str = Field(default="incremental", description="Sync mode: full or incremental")
    batch_size: int = Field(default=1000, description="Batch size for bulk operations")
    parallel_tables: int = Field(default=3, description="Number of tables to sync in parallel")
    from_date: str = Field(default="auto", description="From date for transactions")
    to_date: str = Field(default="auto", description="To date for transactions")
    truncate_on_full_sync: bool = Field(default=False, description="Truncate tables on full sync")
    frequency_minutes: int = Field(default=0, description="Auto sync frequency (0 = disabled)")
    
    @field_validator('mode')
    @classmethod
    def validate_mode(cls, v):
        if v not in ['full', 'incremental']:
            raise ValueError("Mode must be 'full' or 'incremental'")
        return v
    
    class Config:
        env_prefix = "SYNC_"


class AppSettings(BaseSettings):
    """Application settings"""
    app_name: str = "Tally PostgreSQL Connector"
    version: str = "1.0.0"
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")
    cors_origins: list = Field(default=["*"])
    api_prefix: str = "/api/v1"
    
    # Feature flags
    auto_retry: bool = Field(default=True)
    max_retries: int = Field(default=3)
    create_schema: bool = Field(default=True)
    enable_scheduler: bool = Field(default=True)
    enable_redis: bool = Field(default=False)
    redis_url: Optional[str] = Field(default=None)
    
    class Config:
        env_prefix = "APP_"


class Settings:
    """Main settings container"""
    
    def __init__(self):
        self.app = AppSettings()
        self.tally = TallySettings()
        self.postgres = PostgresSettings()
        self.sync = SyncSettings()
        self._load_from_yaml()
    
    def _load_from_yaml(self):
        """Load settings from YAML config file if exists"""
        config_file = Path("config.yaml")
        if config_file.exists():
            with open(config_file, 'r') as f:
                config_data = yaml.safe_load(f)
                
                # Update settings from YAML
                if 'tally' in config_data:
                    for key, value in config_data['tally'].items():
                        if hasattr(self.tally, key):
                            setattr(self.tally, key, value)
                
                if 'postgres' in config_data:
                    for key, value in config_data['postgres'].items():
                        if key == 'schema':
                            setattr(self.postgres, 'db_schema', value)
                        elif hasattr(self.postgres, key):
                            setattr(self.postgres, key, value)
                
                if 'sync' in config_data:
                    for key, value in config_data['sync'].items():
                        if hasattr(self.sync, key):
                            setattr(self.sync, key, value)
                
                if 'app' in config_data:
                    for key, value in config_data['app'].items():
                        if hasattr(self.app, key):
                            setattr(self.app, key, value)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert settings to dictionary"""
        postgres_dict = self.postgres.model_dump()
        # Rename db_schema back to schema for API response
        if 'db_schema' in postgres_dict:
            postgres_dict['schema'] = postgres_dict.pop('db_schema')
        # Remove password from response
        postgres_dict.pop('password', None)
        
        return {
            "app": self.app.model_dump(),
            "tally": self.tally.model_dump(),
            "postgres": postgres_dict,
            "sync": self.sync.model_dump()
        }
    
    def update_from_dict(self, config: Dict[str, Any]):
        """Update settings from dictionary"""
        if 'tally' in config:
            for key, value in config['tally'].items():
                if hasattr(self.tally, key):
                    setattr(self.tally, key, value)
        
        if 'postgres' in config:
            for key, value in config['postgres'].items():
                if key == 'schema':
                    setattr(self.postgres, 'db_schema', value)
                elif hasattr(self.postgres, key):
                    setattr(self.postgres, key, value)
        
        if 'sync' in config:
            for key, value in config['sync'].items():
                if hasattr(self.sync, key):
                    setattr(self.sync, key, value)


# Global settings instance
settings = Settings()