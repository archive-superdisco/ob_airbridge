# Common Issues & Troubleshooting

This guide covers the most frequent issues you'll encounter with Airbridge and how to resolve them quickly.

## 🚨 Critical Issues (Pipeline Won't Start)

### 1. Docker Not Running

**Symptoms:**
```bash
docker.errors.DockerException: Error while fetching server API version
Cannot connect to the Docker daemon at unix:///var/run/docker.sock
```

**Solutions:**
```bash
# macOS
open -a Docker

# Linux (systemd)
sudo systemctl start docker
sudo systemctl enable docker

# Check Docker is working
docker ps
docker run hello-world
```

**Prevention:**
```bash
# Add to ~/.bashrc or ~/.zshrc
alias airbridge-check='docker ps > /dev/null && echo "✅ Docker OK" || echo "❌ Docker not running"'
```

### 2. Python Path Issues

**Symptoms:**
```bash
ModuleNotFoundError: No module named 'airbridge'
ImportError: attempted relative import with no known parent package
```

**Solutions:**
```bash
# Option 1: Run from correct directory
cd src/airbridge
python run.py -r ../../config/your-config.json

# Option 2: Add to Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
python -m airbridge.run -r config/your-config.json

# Option 3: Use absolute imports (modify run.py)
# Change: from .state import main
# To: from airbridge.state import main
```

**Prevention:**
```python
# Create a wrapper script: run_airbridge.py
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
from airbridge.run import main

if __name__ == "__main__":
    main()
```

### 3. Configuration File Not Found

**Symptoms:**
```bash
FileNotFoundError: [Errno 2] No such file or directory: 'config.json'
```

**Solutions:**
```bash
# Check file exists
ls -la config/
find . -name "*.json" -type f

# Use absolute paths
python run.py -r /full/path/to/config.json

# Check current directory
pwd
ls -la
```

**Prevention:**
```bash
# Create a config validator script
#!/bin/bash
# File: scripts/validate-config.sh

CONFIG_FILE="$1"

if [ ! -f "$CONFIG_FILE" ]; then
    echo "❌ Config file not found: $CONFIG_FILE"
    exit 1
fi

# Check JSON is valid
if ! python -m json.tool "$CONFIG_FILE" > /dev/null; then
    echo "❌ Invalid JSON in config file"
    exit 1
fi

echo "✅ Config file is valid"
```

## 🔌 Connection Issues

### 4. Database Connection Refused

**Symptoms:**
```bash
Connection refused
could not connect to server: Connection refused
FATAL: password authentication failed
```

**Diagnosis Steps:**
```bash
# Test basic connectivity
telnet your-db-host 5432
nc -zv your-db-host 5432

# Test with psql directly
psql -h your-db-host -p 5432 -U username -d database

# Check if service is running
sudo systemctl status postgresql  # Linux
brew services list | grep postgres  # macOS
```

**Common Solutions:**

#### Wrong Host/Port
```json
{
  "host": "localhost",     // ❌ Should be actual hostname
  "host": "192.168.1.100", // ✅ Correct IP
  "port": 5432             // ✅ Check actual port
}
```

#### Authentication Issues
```json
{
  "username": "postgres",
  "password": "correct_password",  // ❌ Check password
  "database": "actual_db_name"     // ❌ Check database exists
}
```

#### SSL/TLS Issues
```json
{
  "ssl_mode": {
    "mode": "disable"     // Try this first
  }
}
```

#### Firewall/Network Issues
```bash
# Check if port is open
nmap -p 5432 your-db-host

# Test from same network
ping your-db-host
```

### 5. API Authentication Failures

**Symptoms:**
```bash
401 Unauthorized
403 Forbidden
Invalid API key
```

**Solutions:**

#### Environment Variables
```bash
# Check environment variables are set
echo $STRIPE_SECRET_KEY
echo $SALESFORCE_CLIENT_ID

# Set environment variables
export STRIPE_SECRET_KEY="sk_test_..."
export API_KEY="your-api-key"

# Use .env file
echo "STRIPE_SECRET_KEY=sk_test_..." > .env
```

#### Config File Secrets
```json
{
  "client_secret": "${STRIPE_SECRET_KEY}",  // ✅ Use env vars
  "api_key": "hardcoded-key"                // ❌ Never do this
}
```

#### API Key Validation
```bash
# Test API key manually
curl -H "Authorization: Bearer $API_KEY" https://api.service.com/test

# Check key permissions
curl -H "Authorization: Bearer $API_KEY" https://api.service.com/permissions
```

## 🐳 Docker Issues

### 6. Container Won't Start

**Symptoms:**
```bash
docker: Error response from daemon: pull access denied
Container exited with code 125
```

**Solutions:**

#### Image Not Found
```bash
# Check if image exists
docker images | grep airbyte

# Pull image manually
docker pull airbyte/source-postgres:3.3.20

# List available versions
curl -s https://registry.hub.docker.com/v2/repositories/airbyte/source-postgres/tags/ | jq '.results[].name'
```

#### Out of Disk Space
```bash
# Check disk usage
df -h
docker system df

# Clean up Docker
docker system prune -a
docker volume prune
```

#### Memory Issues
```bash
# Check memory usage
free -h
docker stats

# Increase Docker memory (Docker Desktop)
# Settings > Resources > Memory > Increase limit
```

### 7. Container Networking Issues

**Symptoms:**
```bash
Connection refused from container
Network timeout
```

**Solutions:**

#### Host Networking
```bash
# Run with host network
docker run --network=host airbyte/source-postgres:3.3.20
```

#### Container-to-Host Communication
```json
{
  "host": "host.docker.internal",  // macOS/Windows
  "host": "172.17.0.1"            // Linux
}
```

#### DNS Issues
```bash
# Test DNS resolution from container
docker run --rm alpine nslookup your-db-host
```

## 📊 Data Issues

### 8. Schema Mismatch Errors

**Symptoms:**
```bash
Schema validation failed
Column 'xyz' does not exist
Data type mismatch
```

**Solutions:**

#### Rediscover Schema
```bash
# Regenerate catalog
python run.py --discover \
  --source-config config/source.json \
  --source-image airbyte/source-postgres:3.3.20 \
  > config/new-catalog.json
```

#### Update Catalog Manually
```json
{
  "json_schema": {
    "type": "object",
    "properties": {
      "new_column": {          // ✅ Add new columns
        "type": "string"
      },
      "old_column": {          // ❌ Remove dropped columns
        "type": "integer"      // This will cause errors
      }
    }
  }
}
```

#### Schema Evolution Strategy
```python
# File: scripts/schema-evolution.py

import json
import subprocess

def update_catalog_schema(source_config, source_image, catalog_file):
    """Update catalog with latest schema"""
    
    # Discover current schema
    cmd = [
        "python", "run.py", "--discover",
        "--source-config", source_config,
        "--source-image", source_image
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    new_schema = json.loads(result.stdout)
    
    # Load existing catalog
    with open(catalog_file, 'r') as f:
        catalog = json.load(f)
    
    # Update schema while preserving sync settings
    for stream in catalog.get('streams', []):
        stream_name = stream['stream']['name']
        
        # Find matching stream in new schema
        for new_stream in new_schema.get('streams', []):
            if new_stream['stream']['name'] == stream_name:
                # Update schema but keep sync configuration
                stream['stream']['json_schema'] = new_stream['stream']['json_schema']
                break
    
    # Save updated catalog
    with open(catalog_file, 'w') as f:
        json.dump(catalog, f, indent=2)
    
    print(f"✅ Updated catalog: {catalog_file}")

# Usage
update_catalog_schema(
    "config/source.json",
    "airbyte/source-postgres:3.3.20", 
    "config/catalog.json"
)
```

### 9. Data Quality Issues

**Symptoms:**
```bash
Unexpected null values
Data truncation
Invalid date formats
```

**Solutions:**

#### Add Data Validation
```python
# File: scripts/validate-data.py

import pandas as pd
import json
from pathlib import Path

def validate_output_data(output_dir):
    """Validate pipeline output data"""
    issues = []
    
    for csv_file in Path(output_dir).glob("*.csv"):
        df = pd.read_csv(csv_file)
        
        # Check for completely empty files
        if df.empty:
            issues.append(f"❌ {csv_file.name}: File is empty")
            continue
        
        # Check for excessive null values
        null_percentage = (df.isnull().sum() / len(df)) * 100
        for column, null_pct in null_percentage.items():
            if null_pct > 50:  # More than 50% null
                issues.append(f"⚠️ {csv_file.name}: Column '{column}' is {null_pct:.1f}% null")
        
        # Check for data type issues
        for column in df.columns:
            if column.endswith('_at') or column.endswith('_date'):
                try:
                    pd.to_datetime(df[column])
                except:
                    issues.append(f"❌ {csv_file.name}: Column '{column}' has invalid dates")
        
        # Check for suspicious row counts
        if len(df) < 10:
            issues.append(f"⚠️ {csv_file.name}: Only {len(df)} rows - seems low")
        
        print(f"✅ {csv_file.name}: {len(df)} rows, {len(df.columns)} columns")
    
    # Report issues
    if issues:
        print("\n🚨 Data Quality Issues:")
        for issue in issues:
            print(f"  {issue}")
        return False
    else:
        print("\n✅ All data quality checks passed")
        return True

# Usage
validate_output_data("data/pipeline-output/")
```

## ⚡ Performance Issues

### 10. Slow Pipeline Execution

**Symptoms:**
```bash
Pipeline taking hours instead of minutes
High memory usage
Docker containers consuming too much CPU
```

**Solutions:**

#### Optimize Incremental Syncs
```json
{
  "sync_mode": "incremental",        // ✅ Use incremental
  "cursor_field": ["updated_at"],    // ✅ Ensure indexed
  "destination_sync_mode": "append_dedup"  // ✅ Avoid full rewrites
}
```

#### Reduce Data Volume
```json
{
  "start_date": "2024-01-01T00:00:00Z",  // ✅ Recent data only
  "lookback_window_days": 7,             // ✅ Limit lookback
  "slice_range": 30                      // ✅ Smaller slices
}
```

#### Monitor Resource Usage
```bash
# Monitor during pipeline execution
docker stats
htop
iostat -x 1

# Check for memory leaks
watch -n 5 'docker stats --no-stream'
```

#### Parallel Processing
```python
# File: scripts/parallel-pipelines.py

import subprocess
import concurrent.futures
import json

def run_pipeline(config_file):
    """Run a single pipeline"""
    cmd = ["python", "run.py", "-r", config_file]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return {
        'config': config_file,
        'success': result.returncode == 0,
        'output': result.stdout,
        'error': result.stderr
    }

def run_pipelines_parallel(config_files, max_workers=3):
    """Run multiple pipelines in parallel"""
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_config = {
            executor.submit(run_pipeline, config): config 
            for config in config_files
        }
        
        results = []
        for future in concurrent.futures.as_completed(future_to_config):
            config = future_to_config[future]
            try:
                result = future.result()
                results.append(result)
                
                if result['success']:
                    print(f"✅ {config} completed successfully")
                else:
                    print(f"❌ {config} failed: {result['error']}")
                    
            except Exception as exc:
                print(f"❌ {config} generated an exception: {exc}")
        
        return results

# Usage
configs = [
    "config/pipeline1.json",
    "config/pipeline2.json", 
    "config/pipeline3.json"
]

results = run_pipelines_parallel(configs, max_workers=2)
```

## 🔧 Quick Diagnostic Commands

### System Health Check
```bash
#!/bin/bash
# File: scripts/health-check.sh

echo "🔍 Airbridge Health Check"
echo "========================"

# Check Docker
if docker ps > /dev/null 2>&1; then
    echo "✅ Docker: Running"
    echo "   Containers: $(docker ps -q | wc -l)"
else
    echo "❌ Docker: Not running"
fi

# Check Python
python_version=$(python --version 2>&1)
echo "✅ Python: $python_version"

# Check disk space
disk_usage=$(df / | awk 'NR==2 {print $5}')
echo "💾 Disk Usage: $disk_usage"

# Check memory
if command -v free > /dev/null; then
    memory_usage=$(free | awk 'NR==2{printf "%.1f%%", $3*100/$2}')
    echo "🧠 Memory Usage: $memory_usage"
fi

# Check recent pipeline runs
if [ -d "logs" ]; then
    recent_runs=$(find logs -name "*.json" -mtime -1 | wc -l)
    echo "📊 Recent Runs (24h): $recent_runs"
fi

echo "========================"
```

### Connection Test
```bash
#!/bin/bash
# File: scripts/test-connections.sh

CONFIG_DIR="config/sources"

echo "🔌 Testing Source Connections"
echo "============================="

for config_file in "$CONFIG_DIR"/*.json; do
    if [ -f "$config_file" ]; then
        echo "Testing $(basename "$config_file")..."
        
        # Extract source image from pipeline config
        # This is a simplified example - you'd need to parse the actual config
        python run.py --check-source \
            --source-config "$config_file" \
            --source-image "airbyte/source-postgres:3.3.20" \
            2>/dev/null
        
        if [ $? -eq 0 ]; then
            echo "✅ $(basename "$config_file"): Connection OK"
        else
            echo "❌ $(basename "$config_file"): Connection Failed"
        fi
    fi
done
```

### Log Analysis
```bash
#!/bin/bash
# File: scripts/analyze-logs.sh

LOG_DIR="logs"

echo "📋 Log Analysis"
echo "==============="

# Find recent errors
echo "🚨 Recent Errors:"
find "$LOG_DIR" -name "*.log" -mtime -1 -exec grep -l "ERROR\|FATAL\|Exception" {} \; | head -5

# Count pipeline runs by status
echo "📊 Pipeline Status (24h):"
find "$LOG_DIR" -name "*.json" -mtime -1 -exec grep -h '"status"' {} \; | sort | uniq -c

# Find slow pipelines
echo "⏱️ Slow Pipelines (>5min):"
find "$LOG_DIR" -name "*.json" -mtime -1 -exec grep -l '"duration_seconds": [3-9][0-9][0-9]' {} \;

# Disk usage by logs
echo "💾 Log Disk Usage:"
du -sh "$LOG_DIR"/*
```

## 🆘 Emergency Recovery

### Pipeline Stuck/Hanging
```bash
# Kill all Docker containers
docker kill $(docker ps -q)

# Clean up Docker resources
docker system prune -f

# Restart pipeline with fresh state
rm -rf data/pipeline-state/
python run.py -r config/pipeline.json
```

### Corrupted Output Data
```bash
# Backup corrupted data
mv data/output data/output.corrupted.$(date +%Y%m%d_%H%M%S)

# Run full refresh to regenerate
# Edit config to use full_refresh mode temporarily
python run.py -r config/pipeline.json
```

### Out of Disk Space
```bash
# Emergency cleanup
docker system prune -a -f
rm -rf logs/*.log
rm -rf data/temp/*

# Find large files
find . -type f -size +100M -ls
```

## 📞 Getting Help

### Information to Gather
Before asking for help, collect:

```bash
# System information
uname -a
python --version
docker --version

# Pipeline configuration
cat config/your-pipeline.json

# Recent logs
tail -50 logs/your-pipeline.log

# Error messages
grep -i error logs/your-pipeline.log

# Docker status
docker ps -a
docker images
```

### Useful Resources
- **Airbyte Documentation**: https://docs.airbyte.com/
- **Docker Hub**: https://hub.docker.com/u/airbyte
- **GitHub Issues**: Check the original repository issues
- **Community Forums**: Airbyte Slack community

Remember: Most issues are configuration or environment related. Start with the basics (Docker running, correct paths, valid JSON) before diving into complex solutions! 🎯 