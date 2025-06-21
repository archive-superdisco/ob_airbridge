# Bulkstash Integration: Combining Data + File Workflows

## Overview

You have two powerful tools that work perfectly together:

- **🔄 ob_airbridge** - Handles structured data (APIs, databases, data warehouses)
- **📦 ob_bulkstash** - Handles file operations (cloud storage, SFTP, bulk transfers)

## Why Use Both Together?

### Complementary Strengths

```
┌─────────────────────────────────────────────────────────────┐
│                    COMPLETE DATA PIPELINE                   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │   STRUCTURED    │    │      FILES      │                │
│  │      DATA       │    │   & STORAGE     │                │
│  │                 │    │                 │                │
│  │  ob_airbridge   │    │  ob_bulkstash   │                │
│  │                 │    │                 │                │
│  │ • APIs → DB     │    │ • S3 → GCS      │                │
│  │ • DB → Warehouse│    │ • SFTP sync     │                │
│  │ • Real-time     │    │ • Bulk files    │                │
│  │ • Incremental   │    │ • Backups       │                │
│  └─────────────────┘    └─────────────────┘                │
│           │                       │                        │
│           └───────────┬───────────┘                        │
│                       ▼                                    │
│              ┌─────────────────┐                           │
│              │  DATA PLATFORM  │                           │
│              │                 │                           │
│              │ • Analytics     │                           │
│              │ • ML/AI         │                           │
│              │ • Reporting     │                           │
│              │ • Dashboards    │                           │
│              └─────────────────┘                           │
└─────────────────────────────────────────────────────────────┘
```

### Common Integration Patterns

1. **📊 Analytics Pipeline**
   - Airbridge: Sync transaction data to warehouse
   - Bulkstash: Move report CSVs to visualization tools

2. **🤖 ML/AI Workflow**
   - Airbridge: Stream real-time features to feature store
   - Bulkstash: Transfer training datasets between environments

3. **🔄 Backup & Recovery**
   - Airbridge: Incremental database backups
   - Bulkstash: Full file system backups

4. **🌐 Multi-Cloud Strategy**
   - Airbridge: Replicate databases across clouds
   - Bulkstash: Sync file storage across providers

## Integration Architecture

### Deployment Strategy

Since Railway can only deploy from one repository, here's how to manage both:

#### Option 1: Separate Services (Recommended)

```yaml
# railway.toml for ob_airbridge
[build]
builder = "RAILPACK"

[deploy]
startCommand = "python start.py"
```

```yaml
# railway.toml for ob_bulkstash (separate service)
[build]
builder = "DOCKERFILE"

[deploy]
startCommand = "./docker-entrypoint.sh"
```

#### Option 2: Combined Repository

Create a mono-repo structure:
```
data-platform/
├── airbridge/          # ob_airbridge code
├── bulkstash/         # ob_bulkstash code
├── orchestration/     # Workflow coordination
├── shared/           # Common utilities
└── deploy/           # Deployment configs
```

### Orchestration Options

#### 1. Simple Bash Orchestration

```bash
#!/bin/bash
# File: orchestration/run-pipeline.sh

echo "🚀 Starting data pipeline..."

# Step 1: Sync structured data
echo "📊 Running Airbridge sync..."
cd airbridge
python start.py --config ../configs/stripe-to-warehouse.json

# Step 2: Transfer files
echo "📦 Running Bulkstash transfer..."
cd ../bulkstash
docker run --env-file ../configs/s3-to-gcs.env \
  openbridge/ob_bulkstash \
  rclone sync MYS3:reports/ MYGS:analytics/

echo "✅ Pipeline complete!"
```

#### 2. Python Orchestration

```python
# File: orchestration/pipeline_runner.py

import subprocess
import json
import logging
from datetime import datetime

class DataPipeline:
    def __init__(self, config_path):
        with open(config_path) as f:
            self.config = json.load(f)
    
    def run_airbridge(self, pipeline_name):
        """Run Airbridge data sync"""
        logging.info(f"Starting Airbridge: {pipeline_name}")
        
        cmd = [
            "python", "airbridge/start.py",
            "--config", f"configs/{pipeline_name}.json"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"Airbridge failed: {result.stderr}")
        
        logging.info(f"Airbridge completed: {pipeline_name}")
        return result.stdout
    
    def run_bulkstash(self, transfer_name):
        """Run Bulkstash file transfer"""
        logging.info(f"Starting Bulkstash: {transfer_name}")
        
        cmd = [
            "docker", "run", "--env-file", f"configs/{transfer_name}.env",
            "openbridge/ob_bulkstash",
            "rclone", "sync", 
            self.config["transfers"][transfer_name]["source"],
            self.config["transfers"][transfer_name]["destination"]
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"Bulkstash failed: {result.stderr}")
        
        logging.info(f"Bulkstash completed: {transfer_name}")
        return result.stdout
    
    def run_full_pipeline(self):
        """Run complete data pipeline"""
        try:
            # Run data syncs first
            for pipeline in self.config["airbridge_pipelines"]:
                self.run_airbridge(pipeline)
            
            # Then run file transfers
            for transfer in self.config["bulkstash_transfers"]:
                self.run_bulkstash(transfer)
            
            logging.info("✅ Full pipeline completed successfully")
            
        except Exception as e:
            logging.error(f"❌ Pipeline failed: {e}")
            raise

# Usage
if __name__ == "__main__":
    pipeline = DataPipeline("configs/main_pipeline.json")
    pipeline.run_full_pipeline()
```

#### 3. Advanced: Airflow Integration

```python
# File: orchestration/airflow_dag.py

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'data-team',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'data_pipeline_combined',
    default_args=default_args,
    description='Combined Airbridge + Bulkstash pipeline',
    schedule_interval=timedelta(hours=1),
    catchup=False,
)

# Airbridge tasks
sync_stripe = BashOperator(
    task_id='sync_stripe_data',
    bash_command='cd /opt/airbridge && python start.py --config stripe-to-warehouse.json',
    dag=dag,
)

sync_postgres = BashOperator(
    task_id='sync_postgres_data',
    bash_command='cd /opt/airbridge && python start.py --config postgres-to-s3.json',
    dag=dag,
)

# Bulkstash tasks
transfer_reports = BashOperator(
    task_id='transfer_reports',
    bash_command='''
    docker run --env-file /opt/configs/reports.env \
    openbridge/ob_bulkstash \
    rclone sync MYS3:reports/ MYGS:analytics/
    ''',
    dag=dag,
)

transfer_backups = BashOperator(
    task_id='transfer_backups',
    bash_command='''
    docker run --env-file /opt/configs/backups.env \
    openbridge/ob_bulkstash \
    rclone copy MYS3:backups/ MYGS:archive/
    ''',
    dag=dag,
)

# Dependencies
[sync_stripe, sync_postgres] >> transfer_reports
sync_postgres >> transfer_backups
```

## Configuration Management

### Unified Configuration Structure

```json
{
  "pipeline_name": "ecommerce_analytics",
  "description": "Complete e-commerce data pipeline",
  
  "airbridge": {
    "pipelines": [
      {
        "name": "stripe_sync",
        "source": "stripe",
        "destination": "snowflake",
        "schedule": "0 */6 * * *",
        "config_file": "configs/stripe-to-snowflake.json"
      },
      {
        "name": "postgres_sync", 
        "source": "postgres",
        "destination": "s3",
        "schedule": "0 2 * * *",
        "config_file": "configs/postgres-to-s3.json"
      }
    ]
  },
  
  "bulkstash": {
    "transfers": [
      {
        "name": "reports_sync",
        "source": "MYS3:reports/",
        "destination": "MYGS:analytics/",
        "schedule": "15 */6 * * *",
        "env_file": "configs/s3-to-gcs.env"
      },
      {
        "name": "backup_sync",
        "source": "MYS3:backups/",
        "destination": "MYGS:archive/",
        "schedule": "0 3 * * *",
        "env_file": "configs/backup-sync.env"
      }
    ]
  },
  
  "dependencies": {
    "reports_sync": ["stripe_sync"],
    "backup_sync": ["postgres_sync"]
  }
}
```

### Environment Management

```bash
# File: configs/environments.sh

# Development
export AIRBRIDGE_ENV="development"
export BULKSTASH_ENV="development"
export LOG_LEVEL="DEBUG"

# Staging
export AIRBRIDGE_ENV="staging"
export BULKSTASH_ENV="staging"
export LOG_LEVEL="INFO"

# Production
export AIRBRIDGE_ENV="production"
export BULKSTASH_ENV="production"
export LOG_LEVEL="WARNING"
```

## Monitoring & Alerting

### Combined Monitoring Dashboard

```python
# File: monitoring/dashboard.py

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

st.title("🔄 Data Pipeline Dashboard")

# Tabs for different views
tab1, tab2, tab3 = st.tabs(["📊 Overview", "🔄 Airbridge", "📦 Bulkstash"])

with tab1:
    st.header("Pipeline Status Overview")
    
    # Status indicators
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Airbridge Pipelines", "3", "1")
    
    with col2:
        st.metric("Bulkstash Transfers", "2", "0")
    
    with col3:
        st.metric("Success Rate", "98.5%", "0.2%")
    
    with col4:
        st.metric("Data Volume", "2.3 TB", "0.5 TB")

with tab2:
    st.header("Airbridge Status")
    # Airbridge-specific monitoring
    
with tab3:
    st.header("Bulkstash Status")
    # Bulkstash-specific monitoring
```

### Alerting Configuration

```yaml
# File: monitoring/alerts.yml

airbridge_alerts:
  - name: "Pipeline Failure"
    condition: "exit_code != 0"
    channels: ["slack", "email"]
    severity: "critical"
  
  - name: "Slow Pipeline"
    condition: "duration > 3600"
    channels: ["slack"]
    severity: "warning"

bulkstash_alerts:
  - name: "Transfer Failure"
    condition: "exit_code != 0"
    channels: ["slack", "email"]
    severity: "critical"
  
  - name: "Large File Transfer"
    condition: "size > 10GB"
    channels: ["slack"]
    severity: "info"
```

## Best Practices

### 1. Data Flow Design

```
✅ DO: Design clear data flow
Source → Airbridge → Warehouse → Bulkstash → Analytics

❌ DON'T: Create circular dependencies
Airbridge ↔ Bulkstash ↔ Airbridge
```

### 2. Error Handling

```python
def robust_pipeline():
    try:
        # Run Airbridge
        airbridge_result = run_airbridge()
        
        # Only proceed if successful
        if airbridge_result.success:
            run_bulkstash()
        else:
            send_alert("Airbridge failed, skipping Bulkstash")
            
    except Exception as e:
        send_alert(f"Pipeline failed: {e}")
        # Don't fail silently
        raise
```

### 3. Resource Management

```bash
# Prevent resource conflicts
docker run --memory=2g --cpus=1 openbridge/ob_bulkstash
python start.py --max-workers=2
```

### 4. Scheduling Coordination

```cron
# Stagger execution to avoid conflicts
0 1 * * * /opt/airbridge/run.sh    # 1 AM
0 2 * * * /opt/bulkstash/run.sh    # 2 AM
```

## Next Steps

1. **Choose your integration pattern** based on your needs
2. **Set up unified configuration** for both tools
3. **Implement monitoring** for the combined pipeline
4. **Test thoroughly** in staging before production
5. **Document your workflows** for team collaboration

---

**💡 Pro Tip**: Start simple with bash orchestration, then upgrade to Python or Airflow as your needs grow. The key is having both tools work together seamlessly! 