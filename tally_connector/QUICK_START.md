# Quick Start Guide - Tally PostgreSQL Connector

## 🚀 Get Started in 5 Minutes

### 1. Prerequisites Check
- ✅ Python 3.8+ installed
- ✅ Tally Prime running with XML server on port 9000
- ✅ PostgreSQL database server running
- ✅ Database created (e.g., `tally_db`)

### 2. Configure Connection
Edit `config.yaml`:
```yaml
postgres:
  host: localhost
  port: 5432
  database: tally_db      # Your database name
  username: postgres       # Your username
  password: "yourpassword" # Your password
```

### 3. Create Database Tables
```bash
# Connect to your PostgreSQL database
psql -U postgres -d tally_db

# Run the SQL script
\i sql/create_tables.sql
```

### 4. Start the Connector
```bash
# Option 1: Using the startup script
./start.sh

# Option 2: Direct Python command
python -m app.main
```

### 5. Test Connections
Open your browser and go to: http://localhost:8000/api/v1/docs

Test these endpoints:
1. **Test Tally**: `GET /api/v1/tally/test-connection`
2. **Test PostgreSQL**: `GET /api/v1/postgres/test-connection`

### 6. Run Your First Sync
In the API documentation page:
1. Go to `POST /api/v1/sync/full`
2. Click "Try it out"
3. Set parameters:
   ```json
   {
     "mode": "full",
     "from_date": "2024-04-01",
     "to_date": "2025-03-31",
     "truncate_tables": true
   }
   ```
4. Click "Execute"

### 7. Check Sync Status
- **Status**: `GET /api/v1/sync/status`
- **Last Sync Info**: `GET /api/v1/postgres/last-sync-info`

## 📊 Integration Examples

### Python Integration
```python
import requests

# Trigger sync
response = requests.post(
    "http://localhost:8000/api/v1/sync/full",
    json={
        "from_date": "2024-04-01",
        "to_date": "2025-03-31",
        "truncate_tables": True
    }
)
print(response.json())

# Check status
status = requests.get("http://localhost:8000/api/v1/sync/status")
print(status.json())
```

### cURL Integration
```bash
# Trigger sync
curl -X POST "http://localhost:8000/api/v1/sync/full" \
     -H "Content-Type: application/json" \
     -d '{"from_date":"2024-04-01","to_date":"2025-03-31"}'

# Check status
curl "http://localhost:8000/api/v1/sync/status"
```

## 🔧 Troubleshooting

### Tally Connection Issues
- **Check**: Is Tally running?
- **Check**: XML Server enabled? (F1 → Settings → Connectivity)
- **Fix**: Set "TallyPrime is acting as" to "Both"

### PostgreSQL Connection Issues
- **Check**: Is PostgreSQL service running?
- **Check**: Correct username/password?
- **Check**: Database exists?
- **Fix**: Create database: `CREATE DATABASE tally_db;`

### No Data After Sync
- **Check**: Is a company open in Tally?
- **Check**: Date range contains data?
- **Check**: Tables created in database?

## 📝 Common Operations

### Full Sync (Replace All Data)
```python
POST /api/v1/sync/full
{
  "truncate_tables": true,
  "from_date": "2024-04-01",
  "to_date": "2025-03-31"
}
```

### Incremental Sync (Only Changes)
```python
POST /api/v1/sync/incremental
{
  "from_date": "auto",
  "to_date": "auto"
}
```

### List Companies
```python
GET /api/v1/tally/companies
```

### Validate Configuration
```python
POST /api/v1/config/validate
```

## 📚 Useful Links

- **API Docs**: http://localhost:8000/api/v1/docs
- **Alternative Docs**: http://localhost:8000/api/v1/redoc
- **Health Check**: http://localhost:8000/api/v1/health
- **Logs**: Check `logs/` directory for detailed logs

## 💡 Tips

1. **Use Incremental Sync** for regular updates (faster)
2. **Use Full Sync** for initial load or major corrections
3. **Monitor logs** in `logs/sync.log` for sync details
4. **Set up cron job** for automatic periodic sync
5. **Use background tasks** - sync runs async, API stays responsive

## 🆘 Need Help?

1. Check the full README.md for detailed documentation
2. Review logs in the `logs/` directory
3. Test connections using the `/test-connection` endpoints
4. Validate configuration using `/api/v1/config/validate`

---
**Ready to sync your Tally data!** 🎉