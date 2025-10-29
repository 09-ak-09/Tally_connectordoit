# Tally PostgreSQL Connector

A production-ready FastAPI-based connector for synchronizing data from Tally Prime to PostgreSQL database. This connector provides REST APIs for both full and incremental data synchronization with comprehensive error handling and logging.

## Features

- **Full & Incremental Sync**: Support for both complete data transfer and incremental updates
- **REST API**: Complete REST API for all operations
- **Real-time Status**: Monitor synchronization progress in real-time
- **Auto-retry**: Automatic retry mechanism for failed operations
- **Comprehensive Logging**: Detailed logging with separate files for different log levels
- **Configuration Management**: YAML-based configuration with API for updates
- **Error Handling**: Robust error handling with detailed error messages
- **Async Operations**: Fully asynchronous for better performance

## Prerequisites

- Python 3.8+
- Tally Prime with XML Server enabled (port 9000)
- PostgreSQL database
- Node.js (optional, for running the original utility)

## Installation

1. Clone or copy the `tally_connector` folder to your project:
```bash
cd /path/to/your/project
cp -r "/Users/apple/Desktop/Zenanlyst/Tally Connection/tally_connector" .
```

2. Navigate to the connector directory:
```bash
cd tally_connector
```

3. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

## Configuration

### 1. Enable Tally XML Server

In Tally Prime:
- Press F1 (Help) → Settings → Connectivity
- Set "TallyPrime is acting as" to **Both**
- Note the port number (default: 9000)

### 2. Configure Database Connection

Edit `config.yaml`:

```yaml
tally:
  host: localhost
  port: 9000
  company: ""  # Leave empty or specify company name

postgres:
  host: localhost
  port: 5432
  database: tally_db
  username: postgres
  password: your_password
  schema: public
```

### 3. Create PostgreSQL Database

```sql
CREATE DATABASE tally_db;
```

### 4. Create Tables

Use the SQL scripts from the original utility:

```bash
psql -U postgres -d tally_db -f ../tally-database-loader/platform/postgresql/database-structure.sql
```

For incremental sync support:
```bash
psql -U postgres -d tally_db -f ../tally-database-loader/platform/postgresql/database-structure-incremental.sql
```

## Running the Connector

### Development Mode

```bash
python -m app.main
```

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`

## API Documentation

Once running, access the interactive API documentation at:
- Swagger UI: `http://localhost:8000/api/v1/docs`
- ReDoc: `http://localhost:8000/api/v1/redoc`

## API Endpoints

### Health & Status

- `GET /api/v1/health` - Health check
- `GET /api/v1/` - API information

### Tally Operations

- `GET /api/v1/tally/test-connection` - Test Tally connection
- `GET /api/v1/tally/companies` - List available companies
- `GET /api/v1/tally/company-info` - Get current company info
- `GET /api/v1/tally/alter-ids` - Get current AlterIDs

### PostgreSQL Operations

- `GET /api/v1/postgres/test-connection` - Test database connection
- `GET /api/v1/postgres/schema-status` - Check schema and tables
- `POST /api/v1/postgres/create-schema` - Create schema if not exists
- `GET /api/v1/postgres/last-sync-info` - Get last sync information

### Synchronization

- `POST /api/v1/sync/full` - Perform full synchronization
- `POST /api/v1/sync/incremental` - Perform incremental synchronization
- `POST /api/v1/sync/sync-now` - Sync based on configuration
- `GET /api/v1/sync/status` - Get current sync status
- `POST /api/v1/sync/cancel` - Cancel running sync

### Configuration

- `GET /api/v1/config` - Get current configuration
- `PUT /api/v1/config` - Update configuration
- `POST /api/v1/config/save` - Save configuration to file
- `POST /api/v1/config/validate` - Validate configuration

## Usage Examples

### 1. Test Connections

```python
import requests

# Test Tally connection
response = requests.get("http://localhost:8000/api/v1/tally/test-connection")
print(response.json())

# Test PostgreSQL connection
response = requests.get("http://localhost:8000/api/v1/postgres/test-connection")
print(response.json())
```

### 2. Perform Full Sync

```python
import requests

# Full sync with truncate
data = {
    "mode": "full",
    "from_date": "2024-04-01",
    "to_date": "2025-03-31",
    "truncate_tables": True
}

response = requests.post("http://localhost:8000/api/v1/sync/full", json=data)
print(response.json())

# Check status
response = requests.get("http://localhost:8000/api/v1/sync/status")
print(response.json())
```

### 3. Perform Incremental Sync

```python
import requests

# Incremental sync
data = {
    "mode": "incremental",
    "from_date": "auto",
    "to_date": "auto"
}

response = requests.post("http://localhost:8000/api/v1/sync/incremental", json=data)
print(response.json())
```

## Integration with Your Project

### As a Standalone Service

Run the connector as a separate service and communicate via REST API:

```python
# In your main application
import requests

class TallyConnector:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    def sync_data(self):
        response = requests.post(f"{self.base_url}/api/v1/sync/sync-now")
        return response.json()
    
    def get_status(self):
        response = requests.get(f"{self.base_url}/api/v1/sync/status")
        return response.json()
```

### As an Embedded Module

Import and use directly in your FastAPI application:

```python
from tally_connector.app.core.sync_engine import sync_engine
from tally_connector.app.config import settings

# In your startup event
async def startup():
    await sync_engine.initialize()

# In your endpoint
@app.post("/sync-tally")
async def sync_tally_data():
    result = await sync_engine.perform_full_sync()
    return result
```

## Scheduled Synchronization

For automatic periodic sync, you can:

1. Use cron (Linux/Mac):
```bash
# Add to crontab for hourly sync
0 * * * * curl -X POST http://localhost:8000/api/v1/sync/sync-now
```

2. Use Task Scheduler (Windows)

3. Use the built-in scheduler (coming soon)

## Monitoring & Logging

Logs are stored in the `logs/` directory:
- `tally_connector.log` - All logs
- `errors.log` - Error logs only
- `sync.log` - Synchronization specific logs

## Troubleshooting

### Connection Issues

1. **Tally Connection Failed**:
   - Ensure Tally is running
   - Check if XML Server is enabled (port 9000)
   - Verify firewall settings

2. **PostgreSQL Connection Failed**:
   - Verify database credentials
   - Check if PostgreSQL service is running
   - Ensure database exists

### Sync Issues

1. **No Data Synced**:
   - Check if company is selected in Tally
   - Verify date range covers actual data
   - Check table structures match

2. **Partial Sync**:
   - Check logs for specific errors
   - Verify all required tables exist
   - Ensure sufficient database permissions

## Performance Tips

1. **Batch Size**: Adjust `batch_size` in config for optimal performance
2. **Parallel Tables**: Increase `parallel_tables` for faster sync (requires more resources)
3. **Incremental Sync**: Use incremental sync for regular updates instead of full sync
4. **Database Indexes**: Create indexes on frequently queried columns

## Security Considerations

1. **Credentials**: Never commit `config.yaml` with passwords to version control
2. **Network**: Use SSL/TLS for production deployments
3. **API Authentication**: Add authentication middleware for production use
4. **Data Validation**: Always validate data before database operations

## Contributing

Feel free to enhance this connector for your specific needs. Key areas for extension:
- Additional table mappings
- Custom data transformations
- Authentication and authorization
- WebSocket support for real-time updates
- Additional database support (MySQL, MongoDB, etc.)

## License

This connector is provided as-is for integration with your projects.

## Support

For issues related to:
- Tally configuration: Refer to Tally documentation
- PostgreSQL: Refer to PostgreSQL documentation
- This connector: Check logs and error messages

## Version

Current Version: 1.0.0