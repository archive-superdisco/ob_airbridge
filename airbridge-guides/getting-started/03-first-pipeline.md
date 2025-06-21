# Your First Pipeline

Let's create your first data pipeline using Airbridge! We'll start with a simple example: syncing data from a PostgreSQL database to a CSV file.

## Prerequisites Checklist

Before we start, make sure you have:

- ✅ **Airbridge installed** (see [Installation Guide](./02-installation-setup.md))
- ✅ **Docker running** (`docker ps` should work)
- ✅ **Source system access** (database, API, etc.)
- ✅ **Destination configured** (S3, database, file system, etc.)

## Step 1: Understanding Airbridge Configuration

Airbridge uses **JSON configuration files** to define:

1. **Source configuration** - How to connect to your data source
2. **Destination configuration** - Where to send the data
3. **Catalog configuration** - What data to sync and how
4. **Pipeline configuration** - Ties everything together

## Step 2: Simple Example - PostgreSQL to CSV

Let's create a pipeline that exports user data from PostgreSQL to CSV files.

### Create Directory Structure

```bash
mkdir -p config/{sources,destinations,catalogs}
mkdir -p data/output
mkdir -p logs
```

### Source Configuration

```json
# File: config/sources/postgres-source.json
{
  "host": "localhost",
  "port": 5432,
  "database": "myapp",
  "username": "postgres",
  "password": "password",
  "ssl_mode": {
    "mode": "prefer"
  },
  "schemas": ["public"]
}
```

### Destination Configuration

```json
# File: config/destinations/csv-destination.json
{
  "destination_path": "/data/output",
  "format": {
    "format_type": "CSV",
    "flattening": "Root level flattening",
    "compression": {
      "compression_type": "No Compression"
    }
  }
}
```

### Catalog Configuration

The catalog defines **what data** to sync and **how** to sync it:

```json
# File: config/catalogs/users-catalog.json
{
  "streams": [
    {
      "stream": {
        "name": "users",
        "namespace": "public",
        "json_schema": {
          "type": "object",
          "properties": {
            "id": {
              "type": "integer"
            },
            "email": {
              "type": "string"
            },
            "created_at": {
              "type": "string",
              "format": "date-time"
            },
            "updated_at": {
              "type": "string", 
              "format": "date-time"
            },
            "is_active": {
              "type": "boolean"
            }
          }
        },
        "supported_sync_modes": [
          "full_refresh",
          "incremental"
        ],
        "source_defined_cursor": false,
        "default_cursor_field": ["updated_at"],
        "source_defined_primary_key": [["id"]]
      },
      "sync_mode": "incremental",
      "cursor_field": ["updated_at"],
      "destination_sync_mode": "append",
      "primary_key": [["id"]]
    }
  ]
}
```

### Pipeline Configuration

This ties everything together:

```json
# File: config/postgres-to-csv.json
{
  "airbyte-src-image": "airbyte/source-postgres:3.3.20",
  "airbyte-dst-image": "airbyte/destination-csv:1.0.0",
  "src-config-loc": "./config/sources/postgres-source.json",
  "dst-config-loc": "./config/destinations/csv-destination.json", 
  "catalog-loc": "./config/catalogs/users-catalog.json",
  "output-path": "./data/postgres-sync",
  "job": "postgres-to-csv-sync"
}
```

## Step 3: Test Your Configuration

### Test Source Connection

```bash
cd src/airbridge

# Test if source connector can connect
python run.py --check-source \
  --source-config ../../config/sources/postgres-source.json \
  --source-image airbyte/source-postgres:3.3.20
```

### Test Destination Connection

```bash
# Test if destination connector works
python run.py --check-destination \
  --destination-config ../../config/destinations/csv-destination.json \
  --destination-image airbyte/destination-csv:1.0.0
```

### Discover Available Data

```bash
# See what data is available from your source
python run.py --discover \
  --source-config ../../config/sources/postgres-source.json \
  --source-image airbyte/source-postgres:3.3.20
```

This will show you all available tables and their schemas, which helps you create the catalog configuration.

## Step 4: Run Your First Pipeline

### Basic Run

```bash
cd src/airbridge
python run.py -r ../../config/postgres-to-csv.json
```

### Run with Verbose Logging

```bash
python run.py -r ../../config/postgres-to-csv.json --verbose
```

### Run with Custom Output Directory

```bash
python run.py -r ../../config/postgres-to-csv.json --output ./custom-output
```

## Step 5: Verify Results

### Check Output Files

```bash
# List generated files
ls -la data/postgres-sync/

# View sample data
head -20 data/postgres-sync/public_users.csv
```

### Check Logs

```bash
# View sync logs
cat data/postgres-sync/sync.log

# Check for errors
grep -i error data/postgres-sync/sync.log
```

## Step 6: Understanding Sync Modes

### Full Refresh
- Downloads **all data** every time
- Good for small datasets or when you need complete snapshots

```json
{
  "sync_mode": "full_refresh",
  "destination_sync_mode": "overwrite"
}
```

### Incremental Sync
- Only downloads **new/changed data** since last sync
- Much faster for large datasets
- Requires a **cursor field** (usually a timestamp)

```json
{
  "sync_mode": "incremental", 
  "cursor_field": ["updated_at"],
  "destination_sync_mode": "append"
}
```

### Append vs Upsert
- **Append**: Add new records, keep duplicates
- **Append Dedup**: Add new records, remove duplicates based on primary key

```json
{
  "destination_sync_mode": "append_dedup",
  "primary_key": [["id"]]
}
```

## Step 7: Create a Simple Automation Script

```bash
#!/bin/bash
# File: scripts/first-pipeline.sh

set -e  # Exit on any error

echo "🚀 Starting PostgreSQL to CSV sync..."

# Change to airbridge directory
cd src/airbridge

# Run the sync
if python run.py -r ../../config/postgres-to-csv.json; then
    echo "✅ Sync completed successfully!"
    
    # Show results
    echo "📊 Generated files:"
    ls -la ../../data/postgres-sync/
    
    # Show row count
    if [ -f "../../data/postgres-sync/public_users.csv" ]; then
        row_count=$(wc -l < ../../data/postgres-sync/public_users.csv)
        echo "📈 Synced $((row_count - 1)) user records"
    fi
else
    echo "❌ Sync failed!"
    echo "📋 Check logs at: data/postgres-sync/sync.log"
    exit 1
fi
```

Make it executable and run:

```bash
chmod +x scripts/first-pipeline.sh
./scripts/first-pipeline.sh
```

## Common First-Time Issues

### 1. Docker Not Running
```bash
# Error: Cannot connect to the Docker daemon
# Solution: Start Docker
docker ps
```

### 2. Connection Refused
```bash
# Error: Connection refused to database
# Solution: Check host, port, credentials
```

### 3. Schema Not Found
```bash
# Error: Schema 'public' does not exist
# Solution: Use correct schema name or check permissions
```

### 4. Permission Denied
```bash
# Error: Permission denied for table users
# Solution: Grant SELECT permissions to the user
```

### 5. Connector Version Issues
```bash
# Error: Image not found
# Solution: Check available versions at hub.docker.com
```

## Next Steps

Now that you've run your first pipeline, you can:

1. **[Explore more examples](../../examples/01-popular-integrations.md)** - See real-world use cases
2. **[Set up monitoring](../../workflows/02-monitoring-setup.md)** - Monitor your pipelines
3. **[Learn about scheduling](../../workflows/01-sync-strategy.md)** - Automate your syncs
4. **[Understand connector updates](../../connector-management/01-staying-updated.md)** - Keep connectors current

## Quick Reference

### Essential Commands

```bash
# Run pipeline
python run.py -r config-file.json

# Test source connection
python run.py --check-source --source-config config.json --source-image image:tag

# Discover available data
python run.py --discover --source-config config.json --source-image image:tag

# Run with verbose logging
python run.py -r config-file.json --verbose
```

### Configuration Template

```json
{
  "airbyte-src-image": "airbyte/source-NAME:VERSION",
  "airbyte-dst-image": "airbyte/destination-NAME:VERSION", 
  "src-config-loc": "./config/sources/source.json",
  "dst-config-loc": "./config/destinations/destination.json",
  "catalog-loc": "./config/catalogs/catalog.json",
  "output-path": "./data/sync-output",
  "job": "descriptive-job-name"
}
```

### Directory Structure

```
project/
├── config/
│   ├── sources/
│   ├── destinations/
│   ├── catalogs/
│   └── pipeline-configs.json
├── data/
│   └── sync-outputs/
├── scripts/
│   └── automation-scripts.sh
└── logs/
    └── pipeline-logs.log
```

🎉 **Congratulations!** You've successfully run your first Airbridge pipeline! 