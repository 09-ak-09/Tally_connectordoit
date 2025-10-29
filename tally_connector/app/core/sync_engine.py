"""Synchronization engine for Tally to PostgreSQL data transfer"""

import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from enum import Enum
import json
from app.core.tally_client import TallyClient
from app.core.postgres_client import PostgresClient
from app.models.table_definitions import (
    TableDefinition, FieldType, TableNature,
    MASTER_TABLES, TRANSACTION_TABLES, get_all_tables
)
from app.utils.tdl_generator import TDLGenerator
from app.utils.logger import logger, sync_logger
from app.config import settings


class SyncStatus(Enum):
    """Synchronization status"""
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SyncMode(Enum):
    """Synchronization mode"""
    FULL = "full"
    INCREMENTAL = "incremental"


class SyncEngine:
    """Main synchronization engine"""
    
    def __init__(self):
        self.tally_client = TallyClient()
        self.postgres_client = PostgresClient()
        self.tdl_generator = TDLGenerator()
        self.status = SyncStatus.IDLE
        self.progress: Dict[str, Any] = {}
        self.current_task = None
        self._cancel_requested = False
        
    async def initialize(self):
        """Initialize sync engine"""
        await self.postgres_client.initialize()
        sync_logger.info("Sync engine initialized")
    
    async def shutdown(self):
        """Shutdown sync engine"""
        await self.postgres_client.close()
        sync_logger.info("Sync engine shutdown")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current sync status"""
        return {
            "status": self.status.value,
            "current_task": self.current_task,
            "progress": self.progress,
            "timestamp": datetime.now().isoformat()
        }
    
    def cancel_sync(self):
        """Request cancellation of current sync"""
        if self.status == SyncStatus.RUNNING:
            self._cancel_requested = True
            sync_logger.info("Sync cancellation requested")
    
    async def perform_full_sync(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        truncate_tables: bool = False
    ) -> Dict[str, Any]:
        """Perform full synchronization"""
        
        sync_logger.info(f"Starting full sync (from: {from_date}, to: {to_date}, truncate: {truncate_tables})")
        self.status = SyncStatus.RUNNING
        self._cancel_requested = False
        start_time = datetime.now()
        
        try:
            # Initialize progress tracking
            self.progress = {
                "total_tables": len(MASTER_TABLES) + len(TRANSACTION_TABLES),
                "completed_tables": 0,
                "current_table": "",
                "total_rows": 0,
                "errors": []
            }
            
            # Get company info
            self.current_task = "Getting company information"
            company_info = await self.tally_client.get_current_company_info()
            if not company_info:
                raise ValueError("No active company found in Tally")
            
            sync_logger.info(f"Syncing company: {company_info.get('name')}")
            
            # Auto-detect date range if needed
            if from_date == "auto":
                from_date = company_info.get("books_from", "")
            if to_date == "auto":
                to_date = company_info.get("last_voucher_date", "")
            
            # Create schema if needed
            if settings.app.create_schema:
                self.current_task = "Creating database schema"
                await self.postgres_client.create_schema_if_not_exists()
            
            # Process master tables
            sync_logger.info("Processing master tables...")
            for table_def in MASTER_TABLES:
                if self._cancel_requested:
                    raise InterruptedError("Sync cancelled by user")
                
                await self._sync_table(
                    table_def,
                    from_date=from_date,
                    to_date=to_date,
                    truncate=truncate_tables,
                    company_name=company_info.get("name")
                )
                self.progress["completed_tables"] += 1
            
            # Process transaction tables
            sync_logger.info("Processing transaction tables...")
            for table_def in TRANSACTION_TABLES:
                if self._cancel_requested:
                    raise InterruptedError("Sync cancelled by user")
                
                await self._sync_table(
                    table_def,
                    from_date=from_date,
                    to_date=to_date,
                    truncate=truncate_tables,
                    company_name=company_info.get("name")
                )
                self.progress["completed_tables"] += 1
            
            # Update configuration
            self.current_task = "Updating configuration"
            await self._update_sync_config(company_info, from_date, to_date)
            
            # Calculate duration
            duration = (datetime.now() - start_time).total_seconds()
            
            self.status = SyncStatus.COMPLETED
            self.current_task = None
            
            result = {
                "success": True,
                "mode": "full",
                "company": company_info.get("name"),
                "from_date": from_date,
                "to_date": to_date,
                "tables_synced": self.progress["completed_tables"],
                "total_rows": self.progress["total_rows"],
                "duration_seconds": duration,
                "timestamp": datetime.now().isoformat()
            }
            
            sync_logger.info(f"Full sync completed successfully: {result}")
            return result
            
        except Exception as e:
            self.status = SyncStatus.FAILED
            self.current_task = None
            error_msg = str(e)
            sync_logger.error(f"Full sync failed: {error_msg}")
            
            return {
                "success": False,
                "mode": "full",
                "error": error_msg,
                "tables_synced": self.progress.get("completed_tables", 0),
                "timestamp": datetime.now().isoformat()
            }
    
    async def perform_incremental_sync(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """Perform incremental synchronization"""
        
        sync_logger.info(f"Starting incremental sync (from: {from_date}, to: {to_date})")
        self.status = SyncStatus.RUNNING
        self._cancel_requested = False
        start_time = datetime.now()
        
        try:
            # Initialize progress tracking
            self.progress = {
                "total_tables": 0,
                "completed_tables": 0,
                "current_table": "",
                "total_rows": 0,
                "errors": []
            }
            
            # Get company info and AlterIDs
            self.current_task = "Getting company information"
            company_info = await self.tally_client.get_current_company_info()
            if not company_info:
                raise ValueError("No active company found in Tally")
            
            # Get current AlterIDs from Tally
            current_alter_ids = await self.tally_client.get_alter_ids()
            
            # Get last AlterIDs from database
            last_alter_ids = await self.postgres_client.get_last_alter_ids()
            
            sync_logger.info(f"AlterIDs - Tally: {current_alter_ids}, Database: {last_alter_ids}")
            
            # Check if there are changes
            master_changed = current_alter_ids["master"] != last_alter_ids["master"]
            transaction_changed = current_alter_ids["transaction"] != last_alter_ids["transaction"]
            
            if not master_changed and not transaction_changed:
                sync_logger.info("No changes detected")
                return {
                    "success": True,
                    "mode": "incremental",
                    "company": company_info.get("name"),
                    "message": "No changes detected",
                    "timestamp": datetime.now().isoformat()
                }
            
            # Auto-detect date range if needed
            if from_date == "auto":
                from_date = company_info.get("books_from", "")
            if to_date == "auto":
                to_date = company_info.get("last_voucher_date", "")
            
            tables_to_sync = []
            
            # Process changed master tables
            if master_changed:
                sync_logger.info("Master data changed, syncing master tables...")
                for table_def in MASTER_TABLES:
                    if table_def.nature == TableNature.PRIMARY:
                        tables_to_sync.append((table_def, last_alter_ids["master"]))
            
            # Process changed transaction tables
            if transaction_changed:
                sync_logger.info("Transaction data changed, syncing transaction tables...")
                for table_def in TRANSACTION_TABLES:
                    if table_def.nature == TableNature.PRIMARY:
                        tables_to_sync.append((table_def, last_alter_ids["transaction"]))
            
            self.progress["total_tables"] = len(tables_to_sync)
            
            # Sync changed tables
            for table_def, last_alter_id in tables_to_sync:
                if self._cancel_requested:
                    raise InterruptedError("Sync cancelled by user")
                
                await self._sync_table_incremental(
                    table_def,
                    last_alter_id,
                    from_date=from_date,
                    to_date=to_date
                )
                self.progress["completed_tables"] += 1
            
            # Update configuration with new AlterIDs
            self.current_task = "Updating configuration"
            await self.postgres_client.update_config(
                "Last AlterID Master",
                str(current_alter_ids["master"])
            )
            await self.postgres_client.update_config(
                "Last AlterID Transaction",
                str(current_alter_ids["transaction"])
            )
            await self.postgres_client.update_config(
                "Update Timestamp",
                datetime.now().isoformat()
            )
            
            # Calculate duration
            duration = (datetime.now() - start_time).total_seconds()
            
            self.status = SyncStatus.COMPLETED
            self.current_task = None
            
            result = {
                "success": True,
                "mode": "incremental",
                "company": company_info.get("name"),
                "from_date": from_date,
                "to_date": to_date,
                "tables_synced": self.progress["completed_tables"],
                "total_rows": self.progress["total_rows"],
                "master_changed": master_changed,
                "transaction_changed": transaction_changed,
                "duration_seconds": duration,
                "timestamp": datetime.now().isoformat()
            }
            
            sync_logger.info(f"Incremental sync completed successfully: {result}")
            return result
            
        except Exception as e:
            self.status = SyncStatus.FAILED
            self.current_task = None
            error_msg = str(e)
            sync_logger.error(f"Incremental sync failed: {error_msg}")
            
            return {
                "success": False,
                "mode": "incremental",
                "error": error_msg,
                "tables_synced": self.progress.get("completed_tables", 0),
                "timestamp": datetime.now().isoformat()
            }
    
    async def _sync_table(
        self,
        table_def: TableDefinition,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        truncate: bool = False,
        company_name: Optional[str] = None
    ):
        """Sync a single table with dynamic company-specific naming"""
        
        base_table_name = table_def.name
        
        # Create company-specific table name
        if company_name:
            # Extract just the core company name (before any dash or parenthesis)
            core_company = company_name.split(' - ')[0].split(' (')[0]
            clean_company = core_company.lower().replace(' ', '_').replace('-', '_').replace('.', '')
            clean_company = ''.join(c for c in clean_company if c.isalnum() or c == '_')
            # Ensure table name doesn't exceed PostgreSQL's 63 character limit
            max_company_length = 63 - len(base_table_name) - 1  # -1 for underscore
            if len(clean_company) > max_company_length:
                clean_company = clean_company[:max_company_length]
            table_name = f"{base_table_name}_{clean_company}"
        else:
            table_name = base_table_name
        
        self.current_task = f"Syncing {table_name}"
        self.progress["current_table"] = table_name
        
        sync_logger.info(f"Syncing table: {table_name} for company: {company_name}")
        
        try:
            # Generate TDL XML query first to get the data
            xml_query = self.tdl_generator.generate_table_xml(
                table_def,
                from_date=from_date,
                to_date=to_date,
                company=self.tally_client.company
            )
            
            # Fetch data from Tally
            csv_data = await self.tally_client.fetch_table_data(xml_query)
            
            if not csv_data or csv_data.strip() == "":
                sync_logger.info(f"No data returned for table {table_name}")
                return
            
            # Check if table exists, create dynamically if needed
            if not await self.postgres_client.table_exists(table_name):
                sync_logger.info(f"Table {table_name} does not exist, creating from CSV structure...")
                await self.postgres_client.create_table_from_csv(table_name, csv_data, company_name, table_def)
            else:
                sync_logger.info(f"Using existing table {table_name}")
                # For existing tables, clear data for same company to replace it
                if company_name:
                    await self.postgres_client.execute_query(f"DELETE FROM {table_name} WHERE company_name = '{company_name}'")
            
            # Truncate if requested
            if truncate:
                await self.postgres_client.truncate_table(table_name)
            
            # Process and clean CSV data - minimal processing since we use dynamic structure
            csv_data = self._process_csv_data_simple(csv_data)
            
            # Bulk insert into PostgreSQL (columns will be auto-generated)
            row_count = await self.postgres_client.bulk_insert_csv(table_name, csv_data)
            
            self.progress["total_rows"] += row_count
            sync_logger.info(f"Synced {row_count} rows to {table_name}")
            
        except Exception as e:
            error_msg = f"Error syncing table {table_name}: {str(e)}"
            sync_logger.error(error_msg)
            self.progress["errors"].append(error_msg)
            raise
    
    async def _sync_table_incremental(
        self,
        table_def: TableDefinition,
        last_alter_id: int,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ):
        """Sync a table incrementally"""
        
        table_name = table_def.name
        self.current_task = f"Incrementally syncing {table_name}"
        self.progress["current_table"] = table_name
        
        sync_logger.info(f"Incrementally syncing table: {table_name} (AlterID > {last_alter_id})")
        
        try:
            # Add AlterID filter for incremental sync
            additional_filters = [f"$AlterID > {last_alter_id}"]
            
            # Generate TDL XML query with AlterID filter
            xml_query = self.tdl_generator.generate_table_xml(
                table_def,
                from_date=from_date,
                to_date=to_date,
                company=self.tally_client.company,
                additional_filters=additional_filters
            )
            
            # Fetch changed data from Tally
            csv_data = await self.tally_client.fetch_table_data(xml_query)
            
            if not csv_data or csv_data.strip() == "":
                sync_logger.info(f"No changes for table {table_name}")
                return
            
            # Process CSV data
            csv_data = self._process_csv_data(csv_data, table_def)
            
            # Parse CSV to get GUIDs for deletion
            lines = csv_data.strip().split('\n')
            if len(lines) > 1:  # Has header and data
                header = lines[0].split(',')
                guid_index = header.index('guid') if 'guid' in header else 0
                
                guids = []
                for line in lines[1:]:  # Skip header
                    fields = line.split(',')
                    if len(fields) > guid_index:
                        guid = fields[guid_index].strip('"')
                        guids.append(guid)
                
                # Delete existing records with these GUIDs
                if guids:
                    placeholders = ','.join([f"${i+1}" for i in range(len(guids))])
                    delete_query = f"DELETE FROM {settings.postgres.schema}.{table_name} WHERE guid IN ({placeholders})"
                    deleted = await self.postgres_client.execute_non_query(delete_query, tuple(guids))
                    sync_logger.info(f"Deleted {deleted} existing rows from {table_name}")
            
            # Get column names
            columns = [field.name for field in table_def.fields]
            
            # Bulk insert new/updated data
            row_count = await self.postgres_client.bulk_insert_csv(
                table_name,
                csv_data,
                columns
            )
            
            self.progress["total_rows"] += row_count
            sync_logger.info(f"Inserted {row_count} rows to {table_name}")
            
        except Exception as e:
            error_msg = f"Error incrementally syncing table {table_name}: {str(e)}"
            sync_logger.error(error_msg)
            self.progress["errors"].append(error_msg)
            raise
    
    def _process_csv_data_simple(self, csv_data: str) -> str:
        """Simple CSV processing - normalize to most common field count"""
        lines = csv_data.split('\n')
        processed_lines = []
        
        # Find most common field count
        field_counts = []
        for line in lines:
            if line.strip():
                count = len(line.split('","'))
                field_counts.append(count)
        
        if not field_counts:
            return ""
        
        # Use most common field count
        from collections import Counter
        field_count_distribution = Counter(field_counts)
        target_fields = field_count_distribution.most_common(1)[0][0]
        
        # Normalize all lines to target_fields
        for line in lines:
            line = line.strip()
            if line:
                parts = line.split('","')
                current_count = len(parts)
                
                if current_count < target_fields:
                    # Pad with empty fields
                    while len(parts) < target_fields:
                        parts.append('')
                elif current_count > target_fields:
                    # Truncate to target_fields
                    parts = parts[:target_fields]
                
                # Reconstruct line with proper CSV format
                if len(parts) > 0:
                    # Clean up quotes properly
                    cleaned_parts = []
                    for i, part in enumerate(parts):
                        # Remove extra quotes from each part
                        clean_part = part.strip('"').strip()
                        cleaned_parts.append(clean_part)
                    
                    # Rejoin as proper CSV
                    line = '"' + '","'.join(cleaned_parts) + '"'
                    processed_lines.append(line)
        
        return '\n'.join(processed_lines)
    
    def _process_csv_data(self, csv_data: str, table_def: TableDefinition) -> str:
        """Process and clean CSV data"""
        
        # Replace special null character with NULL
        csv_data = csv_data.replace('ñ', 'NULL')
        
        # Clean up any XML artifacts
        csv_data = csv_data.strip()
        
        # Ensure header line uses field names
        lines = csv_data.split('\n')
        if lines:
            # Replace first line with proper header
            header = ','.join([field.name for field in table_def.fields])
            lines[0] = header
            csv_data = '\n'.join(lines)
        
        return csv_data
    
    async def _update_sync_config(
        self,
        company_info: Dict[str, Any],
        from_date: str,
        to_date: str
    ):
        """Update sync configuration in database"""
        
        config_updates = [
            ("Update Timestamp", datetime.now().isoformat()),
            ("Company Name", company_info.get("name", "")),
            ("Company GUID", company_info.get("guid", "")),
            ("Period From", from_date),
            ("Period To", to_date),
            ("Last AlterID Master", str(company_info.get("alter_id_master", 0))),
            ("Last AlterID Transaction", str(company_info.get("alter_id_transaction", 0)))
        ]
        
        for name, value in config_updates:
            await self.postgres_client.update_config(name, value)
        
        sync_logger.info("Updated sync configuration")


# Global sync engine instance
sync_engine = SyncEngine()