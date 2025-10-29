#!/usr/bin/env python
"""Verify Tally and PostgreSQL connections independently"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.config import settings


async def test_postgres_detailed():
    """Detailed PostgreSQL connection test"""
    print("\n" + "="*60)
    print("POSTGRESQL CONNECTION TEST")
    print("="*60)
    
    from app.core.postgres_client import PostgresClient
    
    client = PostgresClient()
    print(f"Attempting connection to:")
    print(f"  Host: {settings.postgres.host}")
    print(f"  Port: {settings.postgres.port}")
    print(f"  Database: {settings.postgres.database}")
    print(f"  Username: {settings.postgres.username}")
    print(f"  Schema: {settings.postgres.schema}")
    print()
    
    try:
        await client.initialize()
        result = await client.test_connection()
        
        if result['connected']:
            print("✅ CONNECTION SUCCESSFUL!")
            print(f"Database Version: {result['version'][:60]}...")
            
            # Check schema
            schema_exists = await client.execute_query(
                "SELECT EXISTS(SELECT 1 FROM information_schema.schemata WHERE schema_name = $1)",
                (settings.postgres.schema,)
            )
            
            if schema_exists and schema_exists[0].get('exists'):
                print(f"✅ Schema '{settings.postgres.schema}' exists")
                
                # List all tables
                tables = await client.execute_query(
                    """SELECT table_name, 
                       (SELECT COUNT(*) FROM information_schema.columns 
                        WHERE table_schema = t.table_schema 
                        AND table_name = t.table_name) as columns
                    FROM information_schema.tables t
                    WHERE table_schema = $1 
                    ORDER BY table_name""",
                    (settings.postgres.schema,)
                )
                
                print(f"\n📋 Tables in database ({len(tables)} total):")
                print("-" * 40)
                for table in tables:
                    print(f"  • {table['table_name']:<25} ({table['columns']} columns)")
                
                # Check if config table has data
                config_data = await client.execute_query(
                    f"SELECT COUNT(*) as count FROM {settings.postgres.schema}.config"
                )
                print(f"\n📊 Config table rows: {config_data[0]['count']}")
                
            else:
                print(f"⚠️ Schema '{settings.postgres.schema}' does not exist")
                print("Run the API endpoint POST /api/v1/postgres/create-schema to create it")
            
        else:
            print("❌ CONNECTION FAILED!")
            print(f"Error: {result.get('error')}")
            
        await client.close()
        return result['connected']
        
    except Exception as e:
        print(f"❌ CONNECTION ERROR: {str(e)}")
        return False


async def test_tally_detailed():
    """Detailed Tally connection test"""
    print("\n" + "="*60)
    print("TALLY CONNECTION TEST")
    print("="*60)
    
    from app.core.tally_client import TallyClient
    import httpx
    
    client = TallyClient()
    print(f"Attempting connection to:")
    print(f"  Host: {settings.tally.host}")
    print(f"  Port: {settings.tally.port}")
    print(f"  URL: http://{settings.tally.host}:{settings.tally.port}")
    print()
    
    # First, try a simple HTTP connection
    print("Testing basic HTTP connection...")
    try:
        async with httpx.AsyncClient(timeout=5) as http_client:
            response = await http_client.get(f"http://{settings.tally.host}:{settings.tally.port}")
            print(f"  HTTP Response Status: {response.status_code}")
    except httpx.ConnectError:
        print("  ❌ Cannot establish HTTP connection")
        print("\n⚠️ TALLY IS NOT ACCESSIBLE!")
        print("\nTo fix this:")
        print("1. Open Tally Prime")
        print("2. Press F1 (Help) → Settings → Connectivity")
        print("3. Set 'TallyPrime is acting as' to 'Both'")
        print("4. Note the Port number (should be 9000)")
        print("5. Save and restart Tally if needed")
        return False
    except Exception as e:
        print(f"  ❌ HTTP Error: {str(e)}")
    
    # Now try the actual Tally XML test
    try:
        result = await client.test_connection()
        
        if result['connected']:
            print("\n✅ TALLY XML SERVER IS RUNNING!")
            
            # Try to get companies
            try:
                companies = await client.get_companies()
                if companies:
                    print(f"\n📊 Companies found ({len(companies)} total):")
                    for i, company in enumerate(companies[:10], 1):  # Show max 10
                        print(f"  {i}. {company}")
                    if len(companies) > 10:
                        print(f"  ... and {len(companies) - 10} more")
                else:
                    print("\n⚠️ No companies found in Tally")
                    
            except Exception as e:
                print(f"\n⚠️ Could not retrieve companies: {str(e)}")
            
            # Try to get current company info
            try:
                info = await client.get_current_company_info()
                if info:
                    print(f"\n🏢 Active Company Details:")
                    print(f"  Name: {info.get('name', 'N/A')}")
                    print(f"  Books From: {info.get('books_from', 'N/A')}")
                    print(f"  Last Voucher: {info.get('last_voucher_date', 'N/A')}")
                    print(f"  AlterID Master: {info.get('alter_id_master', 0)}")
                    print(f"  AlterID Transaction: {info.get('alter_id_transaction', 0)}")
                else:
                    print("\n⚠️ No active company in Tally")
                    print("Please open a company in Tally before syncing")
                    
            except Exception as e:
                print(f"\n⚠️ Could not get company info: {str(e)}")
            
            return True
            
        else:
            print("\n❌ TALLY CONNECTION FAILED!")
            print(f"Error: {result.get('error')}")
            return False
            
    except Exception as e:
        print(f"\n❌ TALLY ERROR: {str(e)}")
        return False


async def main():
    """Run all connection tests"""
    print("="*60)
    print("TALLY POSTGRESQL CONNECTOR - CONNECTION VERIFICATION")
    print("="*60)
    
    # Test PostgreSQL
    postgres_ok = await test_postgres_detailed()
    
    # Test Tally
    tally_ok = await test_tally_detailed()
    
    # Summary
    print("\n" + "="*60)
    print("CONNECTION SUMMARY")
    print("="*60)
    
    if postgres_ok:
        print("✅ PostgreSQL: CONNECTED & READY")
    else:
        print("❌ PostgreSQL: NOT CONNECTED")
        print("   Fix: Check database credentials in config.yaml")
    
    if tally_ok:
        print("✅ Tally: CONNECTED & READY")
    else:
        print("❌ Tally: NOT CONNECTED")
        print("   Fix: Start Tally and enable XML Server on port 9000")
    
    print("="*60)
    
    if postgres_ok and tally_ok:
        print("\n🎉 ALL CONNECTIONS SUCCESSFUL!")
        print("\nYou can now:")
        print("1. Start the API: python -m app.main")
        print("2. Access docs at: http://localhost:8000/api/v1/docs")
        print("3. Run a sync using the API endpoints")
    elif postgres_ok:
        print("\n⚠️ PostgreSQL is ready but Tally is not accessible")
        print("Start Tally first before running sync operations")
    else:
        print("\n⚠️ Fix connection issues before proceeding")
    
    return postgres_ok and tally_ok


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)