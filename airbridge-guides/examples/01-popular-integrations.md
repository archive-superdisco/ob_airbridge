# Popular Integration Examples

This guide shows real-world examples of common data integration scenarios using Airbridge.

## 1. Stripe to Data Warehouse

### Scenario
Sync Stripe payment data to Snowflake for analytics and reporting.

### Configuration Files

#### Source Configuration
```json
// File: config/sources/stripe-source.json
{
  "client_secret": "${STRIPE_SECRET_KEY}",
  "account_id": "${STRIPE_ACCOUNT_ID}",
  "start_date": "2024-01-01T00:00:00Z",
  "lookback_window_days": 7,
  "slice_range": 365
}
```

#### Destination Configuration
```json
// File: config/destinations/snowflake-destination.json
{
  "host": "${SNOWFLAKE_HOST}",
  "role": "${SNOWFLAKE_ROLE}",
  "warehouse": "${SNOWFLAKE_WAREHOUSE}",
  "database": "${SNOWFLAKE_DATABASE}",
  "schema": "stripe_data",
  "username": "${SNOWFLAKE_USERNAME}",
  "password": "${SNOWFLAKE_PASSWORD}",
  "jdbc_url_params": "CLIENT_SESSION_KEEP_ALIVE=true"
}
```

#### Catalog Configuration
```json
// File: config/catalogs/stripe-catalog.json
{
  "streams": [
    {
      "stream": {
        "name": "customers",
        "json_schema": {
          "type": "object",
          "properties": {
            "id": {"type": "string"},
            "email": {"type": "string"},
            "created": {"type": "integer"},
            "name": {"type": "string"},
            "phone": {"type": "string"}
          }
        }
      },
      "sync_mode": "incremental",
      "cursor_field": ["created"],
      "destination_sync_mode": "append_dedup",
      "primary_key": [["id"]]
    },
    {
      "stream": {
        "name": "charges",
        "json_schema": {
          "type": "object",
          "properties": {
            "id": {"type": "string"},
            "amount": {"type": "integer"},
            "currency": {"type": "string"},
            "created": {"type": "integer"},
            "customer": {"type": "string"},
            "status": {"type": "string"}
          }
        }
      },
      "sync_mode": "incremental",
      "cursor_field": ["created"],
      "destination_sync_mode": "append_dedup",
      "primary_key": [["id"]]
    },
    {
      "stream": {
        "name": "subscriptions",
        "json_schema": {
          "type": "object",
          "properties": {
            "id": {"type": "string"},
            "customer": {"type": "string"},
            "status": {"type": "string"},
            "current_period_start": {"type": "integer"},
            "current_period_end": {"type": "integer"},
            "plan": {"type": "object"}
          }
        }
      },
      "sync_mode": "incremental",
      "cursor_field": ["created"],
      "destination_sync_mode": "append_dedup",
      "primary_key": [["id"]]
    }
  ]
}
```

#### Pipeline Configuration
```json
// File: config/stripe-to-snowflake.json
{
  "airbyte-src-image": "airbyte/source-stripe:4.5.4",
  "airbyte-dst-image": "airbyte/destination-snowflake:3.1.18",
  "src-config-loc": "./config/sources/stripe-source.json",
  "dst-config-loc": "./config/destinations/snowflake-destination.json",
  "catalog-loc": "./config/catalogs/stripe-catalog.json",
  "output-path": "./data/stripe-sync",
  "job": "stripe-to-snowflake-sync"
}
```

#### Environment Variables
```bash
# File: .env
STRIPE_SECRET_KEY=sk_live_your_stripe_secret_key
STRIPE_ACCOUNT_ID=acct_your_account_id
SNOWFLAKE_HOST=your-account.snowflakecomputing.com
SNOWFLAKE_ROLE=ACCOUNTADMIN
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_DATABASE=ANALYTICS
SNOWFLAKE_USERNAME=your_username
SNOWFLAKE_PASSWORD=your_password
```

#### Automation Script
```bash
#!/bin/bash
# File: scripts/stripe-sync.sh

set -e

echo "🚀 Starting Stripe to Snowflake sync..."

# Load environment variables
source .env

# Run the sync
cd src/airbridge
python run.py -r "../../config/stripe-to-snowflake.json"

# Check for errors
if [ $? -eq 0 ]; then
    echo "✅ Stripe sync completed successfully"
    
    # Optional: Send success notification
    if [ -n "$SLACK_WEBHOOK_URL" ]; then
        curl -X POST -H 'Content-type: application/json' \
            --data '{"text":"✅ Stripe to Snowflake sync completed successfully"}' \
            "$SLACK_WEBHOOK_URL"
    fi
else
    echo "❌ Stripe sync failed"
    
    # Optional: Send failure notification
    if [ -n "$SLACK_WEBHOOK_URL" ]; then
        curl -X POST -H 'Content-type: application/json' \
            --data '{"text":"❌ Stripe to Snowflake sync failed - check logs"}' \
            "$SLACK_WEBHOOK_URL"
    fi
    exit 1
fi
```

## 2. PostgreSQL to S3 Data Lake

### Scenario
Export PostgreSQL database tables to S3 for data lake storage and analytics.

### Configuration Files

#### Source Configuration
```json
// File: config/sources/postgres-source.json
{
  "host": "${POSTGRES_HOST}",
  "port": 5432,
  "database": "${POSTGRES_DATABASE}",
  "username": "${POSTGRES_USERNAME}",
  "password": "${POSTGRES_PASSWORD}",
  "ssl_mode": {
    "mode": "require"
  },
  "replication_method": {
    "method": "CDC",
    "plugin": "pgoutput",
    "initial_waiting_seconds": 300
  },
  "schemas": ["public", "analytics"]
}
```

#### Destination Configuration
```json
// File: config/destinations/s3-destination.json
{
  "s3_bucket_name": "${S3_BUCKET_NAME}",
  "s3_bucket_path": "postgres-export",
  "s3_bucket_region": "${AWS_REGION}",
  "access_key_id": "${AWS_ACCESS_KEY_ID}",
  "secret_access_key": "${AWS_SECRET_ACCESS_KEY}",
  "format": {
    "format_type": "Parquet",
    "compression_codec": "snappy"
  },
  "s3_path_format": "${NAMESPACE}/${STREAM_NAME}/${YEAR}/${MONTH}/${DAY}/${EPOCH}_${UUID}"
}
```

#### Catalog Configuration
```json
// File: config/catalogs/postgres-catalog.json
{
  "streams": [
    {
      "stream": {
        "name": "users",
        "namespace": "public",
        "json_schema": {
          "type": "object",
          "properties": {
            "id": {"type": "integer"},
            "email": {"type": "string"},
            "created_at": {"type": "string", "format": "date-time"},
            "updated_at": {"type": "string", "format": "date-time"},
            "is_active": {"type": "boolean"}
          }
        }
      },
      "sync_mode": "incremental",
      "cursor_field": ["updated_at"],
      "destination_sync_mode": "append_dedup",
      "primary_key": [["id"]]
    },
    {
      "stream": {
        "name": "orders",
        "namespace": "public",
        "json_schema": {
          "type": "object",
          "properties": {
            "id": {"type": "integer"},
            "user_id": {"type": "integer"},
            "total_amount": {"type": "number"},
            "status": {"type": "string"},
            "created_at": {"type": "string", "format": "date-time"},
            "updated_at": {"type": "string", "format": "date-time"}
          }
        }
      },
      "sync_mode": "incremental",
      "cursor_field": ["updated_at"],
      "destination_sync_mode": "append_dedup",
      "primary_key": [["id"]]
    }
  ]
}
```

#### Pipeline Configuration
```json
// File: config/postgres-to-s3.json
{
  "airbyte-src-image": "airbyte/source-postgres:3.3.20",
  "airbyte-dst-image": "airbyte/destination-s3:1.0.2",
  "src-config-loc": "./config/sources/postgres-source.json",
  "dst-config-loc": "./config/destinations/s3-destination.json",
  "catalog-loc": "./config/catalogs/postgres-catalog.json",
  "output-path": "./data/postgres-export",
  "job": "postgres-to-s3-export"
}
```

## 3. Multiple APIs to BigQuery

### Scenario
Combine data from multiple APIs (HubSpot, Salesforce, Google Analytics) into BigQuery.

### Configuration Files

#### HubSpot Source
```json
// File: config/sources/hubspot-source.json
{
  "start_date": "2024-01-01T00:00:00Z",
  "credentials": {
    "credentials_title": "Private App Credentials",
    "access_token": "${HUBSPOT_ACCESS_TOKEN}"
  }
}
```

#### Salesforce Source
```json
// File: config/sources/salesforce-source.json
{
  "client_id": "${SALESFORCE_CLIENT_ID}",
  "client_secret": "${SALESFORCE_CLIENT_SECRET}",
  "refresh_token": "${SALESFORCE_REFRESH_TOKEN}",
  "start_date": "2024-01-01T00:00:00Z",
  "is_sandbox": false,
  "streams_criteria": [
    {
      "criteria": "starts_with",
      "value": "Account"
    },
    {
      "criteria": "starts_with", 
      "value": "Contact"
    },
    {
      "criteria": "starts_with",
      "value": "Opportunity"
    }
  ]
}
```

#### BigQuery Destination
```json
// File: config/destinations/bigquery-destination.json
{
  "project_id": "${GCP_PROJECT_ID}",
  "dataset_location": "US",
  "dataset_id": "marketing_data",
  "credentials_json": "${GCP_SERVICE_ACCOUNT_JSON}",
  "loading_method": {
    "method": "Standard Inserts"
  },
  "transformation_priority": "interactive",
  "big_query_client_buffer_size_mb": 15
}
```

#### Multi-Pipeline Script
```bash
#!/bin/bash
# File: scripts/multi-api-sync.sh

set -e

echo "🚀 Starting multi-API to BigQuery sync..."

# Load environment variables
source .env

# Array of pipeline configurations
declare -a pipelines=(
    "config/hubspot-to-bigquery.json"
    "config/salesforce-to-bigquery.json"
    "config/google-analytics-to-bigquery.json"
)

# Function to run a single pipeline
run_pipeline() {
    local config_file="$1"
    local pipeline_name=$(basename "$config_file" .json)
    
    echo "📊 Running $pipeline_name..."
    
    cd src/airbridge
    if python run.py -r "../../$config_file"; then
        echo "✅ $pipeline_name completed successfully"
        return 0
    else
        echo "❌ $pipeline_name failed"
        return 1
    fi
    cd ../..
}

# Run all pipelines
failed_pipelines=()
successful_pipelines=()

for config_file in "${pipelines[@]}"; do
    if run_pipeline "$config_file"; then
        successful_pipelines+=("$config_file")
    else
        failed_pipelines+=("$config_file")
    fi
done

# Report results
echo ""
echo "📈 SYNC SUMMARY"
echo "==============="
echo "✅ Successful: ${#successful_pipelines[@]}"
for pipeline in "${successful_pipelines[@]}"; do
    echo "   - $(basename "$pipeline" .json)"
done

if [ ${#failed_pipelines[@]} -gt 0 ]; then
    echo "❌ Failed: ${#failed_pipelines[@]}"
    for pipeline in "${failed_pipelines[@]}"; do
        echo "   - $(basename "$pipeline" .json)"
    done
    exit 1
else
    echo "🎉 All pipelines completed successfully!"
fi
```

## 4. Real-time CDC Pipeline

### Scenario
Set up real-time Change Data Capture from MySQL to Kafka for event streaming.

### Configuration Files

#### MySQL Source (CDC)
```json
// File: config/sources/mysql-cdc-source.json
{
  "host": "${MYSQL_HOST}",
  "port": 3306,
  "database": "${MYSQL_DATABASE}",
  "username": "${MYSQL_USERNAME}",
  "password": "${MYSQL_PASSWORD}",
  "replication_method": {
    "method": "CDC",
    "server_id": 223344,
    "initial_waiting_seconds": 300,
    "initial_load_timeout_hours": 8,
    "invalid_cdc_cursor_position_behavior": "Re-sync"
  },
  "ssl_mode": {
    "mode": "preferred"
  }
}
```

#### Kafka Destination
```json
// File: config/destinations/kafka-destination.json
{
  "bootstrap_servers": "${KAFKA_BOOTSTRAP_SERVERS}",
  "topic_pattern": "mysql-cdc-${namespace}-${stream}",
  "test_topic": "test-topic",
  "sync_producer": {
    "bootstrap_servers": "${KAFKA_BOOTSTRAP_SERVERS}",
    "buffer_memory": "33554432",
    "compression_type": "snappy",
    "retries": "2147483647",
    "socket_connection_setup_timeout_max_ms": "30000",
    "socket_connection_setup_timeout_ms": "10000"
  },
  "protocol": {
    "security_protocol": "SASL_SSL",
    "sasl_mechanism": "PLAIN",
    "sasl_jaas_config": "org.apache.kafka.common.security.plain.PlainLoginModule required username='${KAFKA_USERNAME}' password='${KAFKA_PASSWORD}';"
  }
}
```

#### CDC Catalog
```json
// File: config/catalogs/mysql-cdc-catalog.json
{
  "streams": [
    {
      "stream": {
        "name": "users",
        "namespace": "myapp",
        "json_schema": {
          "type": "object",
          "properties": {
            "id": {"type": "integer"},
            "email": {"type": "string"},
            "created_at": {"type": "string"},
            "updated_at": {"type": "string"}
          }
        }
      },
      "sync_mode": "incremental",
      "destination_sync_mode": "append",
      "cursor_field": ["updated_at"]
    },
    {
      "stream": {
        "name": "orders",
        "namespace": "myapp", 
        "json_schema": {
          "type": "object",
          "properties": {
            "id": {"type": "integer"},
            "user_id": {"type": "integer"},
            "total": {"type": "number"},
            "status": {"type": "string"},
            "created_at": {"type": "string"},
            "updated_at": {"type": "string"}
          }
        }
      },
      "sync_mode": "incremental",
      "destination_sync_mode": "append",
      "cursor_field": ["updated_at"]
    }
  ]
}
```

#### CDC Pipeline Configuration
```json
// File: config/mysql-cdc-to-kafka.json
{
  "airbyte-src-image": "airbyte/source-mysql:3.4.0",
  "airbyte-dst-image": "airbyte/destination-kafka:2.1.0",
  "src-config-loc": "./config/sources/mysql-cdc-source.json",
  "dst-config-loc": "./config/destinations/kafka-destination.json",
  "catalog-loc": "./config/catalogs/mysql-cdc-catalog.json",
  "output-path": "./data/cdc-sync",
  "job": "mysql-cdc-to-kafka"
}
```

#### CDC Monitoring Script
```python
# File: scripts/monitor-cdc.py
import json
import time
import subprocess
import logging
from datetime import datetime, timedelta

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/cdc-monitor.log'),
        logging.StreamHandler()
    ]
)

class CDCMonitor:
    def __init__(self, config_file):
        self.config_file = config_file
        self.last_run = None
        self.failure_count = 0
        self.max_failures = 3
        
    def run_cdc_sync(self):
        """Run the CDC sync process"""
        try:
            logging.info("Starting CDC sync...")
            
            result = subprocess.run([
                'python', 'src/airbridge/run.py', 
                '-r', self.config_file
            ], capture_output=True, text=True, timeout=3600)
            
            if result.returncode == 0:
                logging.info("CDC sync completed successfully")
                self.failure_count = 0
                self.last_run = datetime.now()
                return True
            else:
                logging.error(f"CDC sync failed: {result.stderr}")
                self.failure_count += 1
                return False
                
        except subprocess.TimeoutExpired:
            logging.error("CDC sync timed out")
            self.failure_count += 1
            return False
        except Exception as e:
            logging.error(f"CDC sync exception: {e}")
            self.failure_count += 1
            return False
    
    def should_restart(self):
        """Check if we should restart the CDC process"""
        if self.last_run is None:
            return True
            
        # Restart if it's been more than 5 minutes since last successful run
        if datetime.now() - self.last_run > timedelta(minutes=5):
            return True
            
        return False
    
    def monitor_loop(self):
        """Main monitoring loop"""
        logging.info("Starting CDC monitoring loop...")
        
        while True:
            try:
                if self.should_restart():
                    if self.failure_count >= self.max_failures:
                        logging.error(f"Max failures ({self.max_failures}) reached. Stopping.")
                        break
                    
                    success = self.run_cdc_sync()
                    
                    if not success:
                        # Wait before retrying
                        wait_time = min(60 * (2 ** self.failure_count), 300)  # Exponential backoff, max 5 minutes
                        logging.info(f"Waiting {wait_time} seconds before retry...")
                        time.sleep(wait_time)
                else:
                    # Check every 30 seconds
                    time.sleep(30)
                    
            except KeyboardInterrupt:
                logging.info("Monitoring stopped by user")
                break
            except Exception as e:
                logging.error(f"Monitor loop error: {e}")
                time.sleep(60)

if __name__ == "__main__":
    monitor = CDCMonitor("config/mysql-cdc-to-kafka.json")
    monitor.monitor_loop()
```

## 5. File Processing Pipeline

### Scenario
Process CSV files from SFTP server, transform them, and load into PostgreSQL.

### Configuration Files

#### SFTP Source
```json
// File: config/sources/sftp-source.json
{
  "user": "${SFTP_USERNAME}",
  "password": "${SFTP_PASSWORD}",
  "host": "${SFTP_HOST}",
  "port": 22,
  "file_types": "csv",
  "folder_path": "/data/incoming",
  "file_pattern": "sales_data_*.csv"
}
```

#### PostgreSQL Destination
```json
// File: config/destinations/postgres-destination.json
{
  "host": "${POSTGRES_HOST}",
  "port": 5432,
  "database": "${POSTGRES_DATABASE}",
  "username": "${POSTGRES_USERNAME}",
  "password": "${POSTGRES_PASSWORD}",
  "schema": "processed_data",
  "ssl_mode": {
    "mode": "require"
  },
  "raw_data_schema": "raw_data"
}
```

#### File Processing Script
```python
# File: scripts/process-files.py
import os
import pandas as pd
import json
import subprocess
from pathlib import Path

class FileProcessor:
    def __init__(self, input_dir="data/input", output_dir="data/processed"):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def process_sales_data(self, file_path):
        """Process sales data CSV file"""
        print(f"Processing {file_path}...")
        
        # Read CSV
        df = pd.read_csv(file_path)
        
        # Data transformations
        df['sale_date'] = pd.to_datetime(df['sale_date'])
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
        df['customer_id'] = df['customer_id'].astype(str)
        
        # Data quality checks
        df = df.dropna(subset=['sale_date', 'amount', 'customer_id'])
        df = df[df['amount'] > 0]
        
        # Add processing metadata
        df['processed_at'] = pd.Timestamp.now()
        df['source_file'] = file_path.name
        
        # Save processed file
        output_file = self.output_dir / f"processed_{file_path.name}"
        df.to_csv(output_file, index=False)
        
        print(f"✅ Processed {len(df)} records to {output_file}")
        return output_file
    
    def run_airbridge_sync(self, config_file):
        """Run Airbridge sync after processing"""
        try:
            result = subprocess.run([
                'python', 'src/airbridge/run.py',
                '-r', config_file
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Airbridge sync completed")
                return True
            else:
                print(f"❌ Airbridge sync failed: {result.stderr}")
                return False
        except Exception as e:
            print(f"❌ Airbridge sync error: {e}")
            return False
    
    def process_all_files(self):
        """Process all files in input directory"""
        processed_files = []
        
        for file_path in self.input_dir.glob("*.csv"):
            try:
                processed_file = self.process_sales_data(file_path)
                processed_files.append(processed_file)
                
                # Move original file to processed folder
                processed_dir = self.input_dir / "processed"
                processed_dir.mkdir(exist_ok=True)
                file_path.rename(processed_dir / file_path.name)
                
            except Exception as e:
                print(f"❌ Error processing {file_path}: {e}")
        
        return processed_files

if __name__ == "__main__":
    processor = FileProcessor()
    
    # Process files
    processed_files = processor.process_all_files()
    
    if processed_files:
        print(f"📊 Processed {len(processed_files)} files")
        
        # Run Airbridge sync
        processor.run_airbridge_sync("config/files-to-postgres.json")
    else:
        print("No files to process")
```

## 6. Scheduled Batch Processing

### Scenario
Run multiple data pipelines on different schedules using cron jobs.

### Cron Configuration

```bash
# File: scripts/setup-cron.sh
#!/bin/bash

# Backup existing crontab
crontab -l > crontab_backup_$(date +%Y%m%d_%H%M%S).txt

# Create new crontab entries
cat > airbridge_crontab << 'EOF'
# Airbridge Data Pipeline Schedules

# Daily at 2 AM - Stripe to Snowflake
0 2 * * * /path/to/project/scripts/stripe-sync.sh >> /path/to/project/logs/cron-stripe.log 2>&1

# Every 4 hours - PostgreSQL to S3
0 */4 * * * /path/to/project/scripts/postgres-export.sh >> /path/to/project/logs/cron-postgres.log 2>&1

# Weekly on Sundays at 3 AM - Full data refresh
0 3 * * 0 /path/to/project/scripts/weekly-refresh.sh >> /path/to/project/logs/cron-weekly.log 2>&1

# Every 15 minutes - File processing
*/15 * * * * /path/to/project/scripts/process-files.sh >> /path/to/project/logs/cron-files.log 2>&1

# Daily at 6 AM - Connector updates check
0 6 * * * /path/to/project/scripts/monitor-airbyte-releases.sh >> /path/to/project/logs/cron-updates.log 2>&1

EOF

# Install new crontab
crontab airbridge_crontab

echo "✅ Cron jobs installed successfully"
echo "📋 Current crontab:"
crontab -l
```

### Centralized Scheduler Script

```python
# File: scripts/scheduler.py
import schedule
import time
import subprocess
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log'),
        logging.StreamHandler()
    ]
)

class PipelineScheduler:
    def __init__(self):
        self.jobs = {}
    
    def run_pipeline(self, name, config_file):
        """Run a specific pipeline"""
        logging.info(f"Starting pipeline: {name}")
        
        try:
            result = subprocess.run([
                'python', 'src/airbridge/run.py',
                '-r', config_file
            ], capture_output=True, text=True, timeout=3600)
            
            if result.returncode == 0:
                logging.info(f"✅ Pipeline {name} completed successfully")
            else:
                logging.error(f"❌ Pipeline {name} failed: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            logging.error(f"⏰ Pipeline {name} timed out")
        except Exception as e:
            logging.error(f"💥 Pipeline {name} error: {e}")
    
    def setup_schedules(self):
        """Set up all scheduled jobs"""
        
        # Daily jobs
        schedule.every().day.at("02:00").do(
            self.run_pipeline, "stripe-sync", "config/stripe-to-snowflake.json"
        )
        
        schedule.every().day.at("03:00").do(
            self.run_pipeline, "hubspot-sync", "config/hubspot-to-bigquery.json"
        )
        
        # Every 4 hours
        schedule.every(4).hours.do(
            self.run_pipeline, "postgres-export", "config/postgres-to-s3.json"
        )
        
        # Every 15 minutes
        schedule.every(15).minutes.do(
            self.run_pipeline, "file-processing", "config/files-to-postgres.json"
        )
        
        # Weekly jobs
        schedule.every().sunday.at("04:00").do(
            self.run_pipeline, "weekly-refresh", "config/full-refresh.json"
        )
        
        logging.info("📅 All schedules set up")
    
    def run_scheduler(self):
        """Run the main scheduler loop"""
        logging.info("🚀 Starting pipeline scheduler...")
        
        self.setup_schedules()
        
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except KeyboardInterrupt:
                logging.info("Scheduler stopped by user")
                break
            except Exception as e:
                logging.error(f"Scheduler error: {e}")
                time.sleep(60)

if __name__ == "__main__":
    scheduler = PipelineScheduler()
    scheduler.run_scheduler()
```

## Quick Reference

### Running Examples

```bash
# Single pipeline
./scripts/stripe-sync.sh

# Multiple pipelines
./scripts/multi-api-sync.sh

# File processing
python scripts/process-files.py

# CDC monitoring
python scripts/monitor-cdc.py

# Scheduler
python scripts/scheduler.py
```

### Environment Setup

```bash
# Copy example environment file
cp .env.example .env

# Edit with your credentials
nano .env

# Make scripts executable
chmod +x scripts/*.sh

# Set up cron jobs
./scripts/setup-cron.sh
```

### Common Patterns

1. **Always use environment variables** for sensitive data
2. **Pin connector versions** in production
3. **Set up monitoring and alerting** for critical pipelines
4. **Use incremental sync** when possible
5. **Implement proper error handling** and retries
6. **Log everything** for debugging and monitoring

## Next Steps

1. **[Set up monitoring](../workflows/02-monitoring-setup.md)** - Monitor your pipelines
2. **[Learn troubleshooting](../troubleshooting/01-common-issues.md)** - Fix common problems
3. **[Optimize performance](../workflows/03-performance-optimization.md)** - Make pipelines faster 