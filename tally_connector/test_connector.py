#!/usr/bin/env python
"""Test script for Tally PostgreSQL Connector"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.tally_client import TallyClient
from app.core.postgres_client import PostgresClient
from app.config import settings


async def test_tally_connection():
    """Test Tally connection"""
    print("\n=== Testing Tally Connection ===")
    client = TallyClient()
    
    result = await client.test_connection()
    if result["connected"]:
        print(f"✅ Connected to Tally at {result['host']}:{result['port']}")
        
        # Get companies
        companies = await client.get_companies()
        if companies:
            print(f"📊 Found {len(companies)} companies:")
            for company in companies[:5]:  # Show first 5
                print(f"   - {company}")
        
        # Get company info
        info = await client.get_current_company_info()
        if info:
            print(f"🏢 Active Company: {info.get('name')}")
            print(f"   Books From: {info.get('books_from')}")
            print(f"   Last Voucher: {info.get('last_voucher_date')}")
        
        # Get AlterIDs
        alter_ids = await client.get_alter_ids()
        print(f"🔢 AlterIDs - Master: {alter_ids['master']}, Transaction: {alter_ids['transaction']}")
        
        return True
    else:
        print(f"❌ Failed to connect to Tally: {result.get('error')}")
        return False


async def test_postgres_connection():
    """Test PostgreSQL connection"""
    print("\n=== Testing PostgreSQL Connection ===")
    client = PostgresClient()
    
    try:
        await client.initialize()
        result = await client.test_connection()
        
        if result["connected"]:
            print(f"✅ Connected to PostgreSQL at {result['host']}:{result['port']}")
            print(f"   Database: {result['database']}")
            print(f"   Version: {result['version'][:50]}...")
            
            # Check schema
            schema_exists = await client.execute_query(
                "SELECT EXISTS(SELECT 1 FROM information_schema.schemata WHERE schema_name = $1)",
                (settings.postgres.schema,)
            )
            
            if schema_exists and schema_exists[0].get('exists'):
                print(f"✅ Schema '{settings.postgres.schema}' exists")
                
                # Check tables
                tables = await client.execute_query(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = $1",
                    (settings.postgres.schema,)
                )
                print(f"📋 Found {len(tables)} tables in schema")
            else:
                print(f"⚠️  Schema '{settings.postgres.schema}' does not exist")
                print("   Run: POST /api/v1/postgres/create-schema to create it")
            
            await client.close()
            return True
        else:
            print(f"❌ Failed to connect to PostgreSQL: {result.get('error')}")
            await client.close()
            return False
    except Exception as e:
        print(f"❌ PostgreSQL connection error: {str(e)}")
        return False


async def test_sync_engine():
    """Test sync engine initialization"""
    print("\n=== Testing Sync Engine ===")
    from app.core.sync_engine import sync_engine
    
    try:
        await sync_engine.initialize()
        print("✅ Sync engine initialized successfully")
        
        status = sync_engine.get_status()
        print(f"📊 Sync Status: {status['status']}")
        
        await sync_engine.shutdown()
        return True
    except Exception as e:
        print(f"❌ Sync engine error: {str(e)}")
        return False


async def main():
    """Run all tests"""
    print("=" * 50)
    print("Tally PostgreSQL Connector Test Suite")
    print("=" * 50)
    
    # Load configuration
    print(f"\n📁 Configuration loaded from: config.yaml")
    print(f"   Tally: {settings.tally.host}:{settings.tally.port}")
    print(f"   PostgreSQL: {settings.postgres.host}:{settings.postgres.port}/{settings.postgres.database}")
    print(f"   Sync Mode: {settings.sync.mode}")
    
    # Run tests
    results = []
    
    # Test Tally
    tally_ok = await test_tally_connection()
    results.append(("Tally Connection", tally_ok))
    
    # Test PostgreSQL
    postgres_ok = await test_postgres_connection()
    results.append(("PostgreSQL Connection", postgres_ok))
    
    # Test Sync Engine
    if tally_ok and postgres_ok:
        sync_ok = await test_sync_engine()
        results.append(("Sync Engine", sync_ok))
    else:
        print("\n⚠️  Skipping Sync Engine test (connections failed)")
    
    # Summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    
    all_passed = True
    for test_name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False
    
    print("=" * 50)
    
    if all_passed:
        print("\n🎉 All tests passed! The connector is ready to use.")
        print("\nTo start the API server, run:")
        print("  python -m app.main")
        print("\nThen access the API documentation at:")
        print("  http://localhost:8000/api/v1/docs")
    else:
        print("\n⚠️  Some tests failed. Please check your configuration and connections.")
        print("\nCommon issues:")
        print("1. Tally: Ensure Tally is running and XML server is enabled on port 9000")
        print("2. PostgreSQL: Check database credentials and ensure database exists")
        print("3. Configuration: Verify settings in config.yaml")
    
    return all_passed


if __name__ == "__main__":
    # Run the async main function
    success = asyncio.run(main())
    sys.exit(0 if success else 1)