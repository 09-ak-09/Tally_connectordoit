#!/usr/bin/env python3
"""
Data Export Tool for Tally PostgreSQL Connector
Exports data from PostgreSQL tables to CSV, JSON, and Excel formats
"""

import asyncio
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import argparse

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

from app.core.postgres_client import PostgresClient


class DataExporter:
    """Export data from PostgreSQL tables to various formats"""
    
    def __init__(self):
        self.client = None
        
    async def initialize(self):
        """Initialize database connection"""
        self.client = PostgresClient()
        await self.client.initialize()
        
    async def close(self):
        """Close database connection"""
        if self.client:
            await self.client.close()
            
    async def list_tables(self) -> List[Dict[str, Any]]:
        """List all available tables with row counts"""
        query = '''
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND (table_name LIKE '%zenalyst%' OR table_name LIKE '%leo_metal%' OR table_name LIKE 'mst_%' OR table_name LIKE 'trn_%')
        ORDER BY table_name
        '''
        
        tables = await self.client.execute_query(query)
        table_info = []
        
        for table in tables:
            table_name = table['table_name']
            try:
                count_result = await self.client.execute_query(f'SELECT COUNT(*) as count FROM {table_name}')
                row_count = count_result[0]['count'] if count_result else 0
                table_info.append({
                    'name': table_name,
                    'rows': row_count
                })
            except Exception as e:
                table_info.append({
                    'name': table_name,
                    'rows': f'Error: {str(e)}'
                })
                
        return table_info
        
    async def export_table(
        self, 
        table_name: str, 
        formats: List[str] = ['csv', 'json'],
        limit: Optional[int] = None,
        where_clause: Optional[str] = None
    ) -> Dict[str, str]:
        """Export table data to specified formats"""
        
        # Build query
        query = f'SELECT * FROM {table_name}'
        if where_clause:
            query += f' WHERE {where_clause}'
        query += ' ORDER BY id'
        if limit:
            query += f' LIMIT {limit}'
            
        print(f"Executing query: {query}")
        
        try:
            data = await self.client.execute_query(query)
        except Exception as e:
            raise Exception(f"Error querying table {table_name}: {str(e)}")
            
        if not data:
            raise Exception(f"No data found in table {table_name}")
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        exported_files = {}
        
        # Export to CSV
        if 'csv' in formats:
            csv_filename = f'{table_name}_export_{timestamp}.csv'
            
            with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = data[0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)
                
            exported_files['csv'] = csv_filename
            print(f"✓ Exported {len(data)} records to {csv_filename}")
            
        # Export to JSON
        if 'json' in formats:
            json_filename = f'{table_name}_export_{timestamp}.json'
            
            # Convert data for JSON (handle datetime objects)
            json_data = []
            for row in data:
                json_row = {}
                for key, value in row.items():
                    if hasattr(value, 'isoformat'):  # datetime object
                        json_row[key] = value.isoformat()
                    else:
                        json_row[key] = value
                json_data.append(json_row)
                
            with open(json_filename, 'w', encoding='utf-8') as jsonfile:
                json.dump(json_data, jsonfile, indent=2, ensure_ascii=False)
                
            exported_files['json'] = json_filename
            print(f"✓ Exported {len(data)} records to {json_filename}")
            
        # Export to Excel (if pandas is available)
        if 'excel' in formats:
            if PANDAS_AVAILABLE:
                excel_filename = f'{table_name}_export_{timestamp}.xlsx'
                
                # Convert to DataFrame
                df = pd.DataFrame(data)
                
                # Write to Excel with formatting
                with pd.ExcelWriter(excel_filename, engine='xlsxwriter') as writer:
                    df.to_excel(writer, sheet_name='Data', index=False)
                    
                    # Get workbook and worksheet
                    workbook = writer.book
                    worksheet = writer.sheets['Data']
                    
                    # Add formatting
                    header_format = workbook.add_format({
                        'bold': True,
                        'bg_color': '#4CAF50',
                        'font_color': 'white',
                        'border': 1
                    })
                    
                    # Apply header formatting
                    for col_num, value in enumerate(df.columns.values):
                        worksheet.write(0, col_num, value, header_format)
                        # Auto-adjust column width
                        worksheet.set_column(col_num, col_num, len(str(value)) + 5)
                        
                exported_files['excel'] = excel_filename
                print(f"✓ Exported {len(data)} records to {excel_filename}")
            else:
                print("⚠ Excel export skipped - pandas/xlsxwriter not available")
                
        return exported_files
        
    async def export_all_tables(self, formats: List[str] = ['csv']):
        """Export all tables to specified formats"""
        tables = await self.list_tables()
        
        print(f"Exporting {len(tables)} tables...")
        all_files = {}
        
        for table_info in tables:
            table_name = table_info['name']
            if isinstance(table_info['rows'], int) and table_info['rows'] > 0:
                try:
                    print(f"\n=== Exporting {table_name} ({table_info['rows']} rows) ===")
                    files = await self.export_table(table_name, formats)
                    all_files[table_name] = files
                except Exception as e:
                    print(f"✗ Failed to export {table_name}: {str(e)}")
                    
        return all_files
        
    def display_sample_data(self, table_name: str, data: List[Dict], num_samples: int = 3):
        """Display sample data in a readable format"""
        print(f"\nSample records from {table_name}:")
        print("=" * 100)
        
        for i, row in enumerate(data[:num_samples], 1):
            print(f"\nRecord {i}:")
            for key, value in row.items():
                if key not in ['id', 'sync_timestamp']:  # Skip internal fields
                    print(f"  {key}: {value}")


async def main():
    """Main function for command line usage"""
    parser = argparse.ArgumentParser(description='Export Tally PostgreSQL data')
    parser.add_argument('--table', '-t', help='Specific table to export')
    parser.add_argument('--format', '-f', choices=['csv', 'json', 'excel'], 
                       action='append', help='Export format(s)')
    parser.add_argument('--limit', '-l', type=int, help='Limit number of records')
    parser.add_argument('--where', '-w', help='WHERE clause for filtering')
    parser.add_argument('--list', action='store_true', help='List all available tables')
    parser.add_argument('--all', action='store_true', help='Export all tables')
    
    args = parser.parse_args()
    
    # Default formats
    if not args.format:
        args.format = ['csv', 'json']
        
    exporter = DataExporter()
    
    try:
        await exporter.initialize()
        
        if args.list:
            # List all tables
            tables = await exporter.list_tables()
            print("Available tables:")
            print("-" * 50)
            for i, table_info in enumerate(tables, 1):
                print(f"{i:2d}. {table_info['name']} ({table_info['rows']} rows)")
                
        elif args.all:
            # Export all tables
            await exporter.export_all_tables(args.format)
            
        elif args.table:
            # Export specific table
            files = await exporter.export_table(
                args.table, 
                args.format, 
                args.limit, 
                args.where
            )
            
            print(f"\n=== Export Complete ===")
            print(f"Table: {args.table}")
            for format_type, filename in files.items():
                print(f"{format_type.upper()}: {filename}")
                
        else:
            # Interactive mode
            tables = await exporter.list_tables()
            print("Available tables:")
            print("-" * 50)
            for i, table_info in enumerate(tables, 1):
                print(f"{i:2d}. {table_info['name']} ({table_info['rows']} rows)")
                
            try:
                choice = int(input("\nEnter table number to export (0 for all): "))
                if choice == 0:
                    await exporter.export_all_tables(args.format)
                elif 1 <= choice <= len(tables):
                    table_name = tables[choice - 1]['name']
                    files = await exporter.export_table(table_name, args.format)
                    
                    print(f"\n=== Export Complete ===")
                    for format_type, filename in files.items():
                        print(f"{format_type.upper()}: {filename}")
                else:
                    print("Invalid selection")
            except (ValueError, KeyboardInterrupt):
                print("\nExport cancelled")
                
    except Exception as e:
        print(f"Error: {str(e)}")
        return 1
        
    finally:
        await exporter.close()
        
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))