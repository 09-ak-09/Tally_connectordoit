#!/usr/bin/env python3
"""
Script to check what data is currently in the PostgreSQL database
"""

import asyncio
import asyncpg

async def check_database_data():
    """Check what data is currently in the database"""
    
    # Connect to PostgreSQL using config values
    conn = await asyncpg.connect(
        host="localhost",
        port=5432,
        database="tally_dbzenalystai",
        user="postgres",
        password="2003"
    )
    
    try:
        # Get list of all tables
        tables = await conn.fetch("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            ORDER BY table_name
        """)
        
        print("=== DATABASE TABLES AND ROW COUNTS ===\n")
        
        total_rows = 0
        for table in tables:
            table_name = table['table_name']
            
            # Get row count for each table
            try:
                count_result = await conn.fetchval(f'SELECT COUNT(*) FROM "{table_name}"')
                total_rows += count_result
                print(f"{table_name:<60} | {count_result:>8} rows")
                
                # Show sample data for non-empty tables
                if count_result > 0:
                    sample = await conn.fetch(f'SELECT * FROM "{table_name}" LIMIT 3')
                    if sample:
                        columns = list(sample[0].keys())
                        print(f"  Columns: {', '.join(columns[:5])}{'...' if len(columns) > 5 else ''}")
                        print()
                        
            except Exception as e:
                print(f"{table_name:<60} | ERROR: {e}")
        
        print(f"\n=== SUMMARY ===")
        print(f"Total tables: {len(tables)}")
        print(f"Total rows across all tables: {total_rows}")
        
        # Check for company-specific data
        print(f"\n=== COMPANY DATA BREAKDOWN ===")
        company_tables = {}
        for table in tables:
            table_name = table['table_name']
            if '_' in table_name and not table_name.startswith('_'):
                parts = table_name.split('_')
                if len(parts) > 2:
                    company_part = '_'.join(parts[2:])
                    if company_part not in company_tables:
                        company_tables[company_part] = []
                    count = await conn.fetchval(f'SELECT COUNT(*) FROM "{table_name}"')
                    company_tables[company_part].append((table_name, count))
        
        for company, tables_list in company_tables.items():
            total_company_rows = sum(count for _, count in tables_list)
            print(f"\n{company.upper()}:")
            for table_name, count in tables_list:
                base_table = '_'.join(table_name.split('_')[:2])
                print(f"  {base_table:<30} | {count:>8} rows")
            print(f"  {'TOTAL':<30} | {total_company_rows:>8} rows")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(check_database_data())