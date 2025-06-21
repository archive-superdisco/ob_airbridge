# Monitoring Setup for Airbridge Pipelines

## Why Monitor Your Pipelines?

Data pipelines can fail for many reasons:
- 🔌 **Source system downtime** or connectivity issues
- 🗄️ **Schema changes** in source or destination systems
- 📊 **Data quality issues** (null values, format changes)
- 🐳 **Docker/infrastructure problems**
- 🔄 **Connector updates** that break compatibility

**Monitoring helps you:**
- 🚨 **Detect failures quickly** 
- 📈 **Track pipeline performance**
- 📊 **Monitor data quality**
- 🔍 **Debug issues faster**

## Monitoring Strategy

### 1. Multi-Level Monitoring

```
┌─────────────────┐
│   ALERTING      │ ← Slack/Email notifications
├─────────────────┤
│   DASHBOARDS    │ ← Visual monitoring
├─────────────────┤  
│   LOGGING       │ ← Detailed execution logs
├─────────────────┤
│   HEALTH CHECKS │ ← Basic up/down monitoring
└─────────────────┘
```

### 2. What to Monitor

#### Pipeline Health
- ✅ **Success/failure status**
- ⏱️ **Execution duration**
- 🔄 **Last successful run time**
- 📊 **Record counts processed**

#### Data Quality
- 📈 **Row count changes** (sudden drops/spikes)
- 🔍 **Schema drift detection**
- ❌ **Data validation failures**
- 📊 **Null value percentages**

#### Infrastructure
- 🐳 **Docker container health**
- 💾 **Disk space usage**
- 🌐 **Network connectivity**
- 🔧 **Connector version tracking**

## Implementation Guide

### Step 1: Enhanced Logging Setup

Create a comprehensive logging wrapper:

```python
# File: monitoring/pipeline_logger.py

import logging
import json
import time
from datetime import datetime
from pathlib import Path
import psutil
import docker

class PipelineLogger:
    def __init__(self, pipeline_name, log_dir="logs"):
        self.pipeline_name = pipeline_name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Setup structured logging
        self.setup_logging()
        
        # Pipeline metrics
        self.start_time = None
        self.metrics = {
            "pipeline_name": pipeline_name,
            "start_time": None,
            "end_time": None,
            "duration_seconds": None,
            "status": "running",
            "records_processed": 0,
            "errors": [],
            "warnings": [],
            "system_metrics": {}
        }
    
    def setup_logging(self):
        """Setup both file and structured logging"""
        
        # Create formatters
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        json_formatter = logging.Formatter(
            '%(asctime)s - %(message)s'
        )
        
        # File handler for human-readable logs
        file_handler = logging.FileHandler(
            self.log_dir / f"{self.pipeline_name}.log"
        )
        file_handler.setFormatter(file_formatter)
        
        # JSON handler for structured logs
        json_handler = logging.FileHandler(
            self.log_dir / f"{self.pipeline_name}.json"
        )
        json_handler.setFormatter(json_formatter)
        
        # Setup logger
        self.logger = logging.getLogger(self.pipeline_name)
        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(file_handler)
        self.logger.addHandler(json_handler)
    
    def start_pipeline(self):
        """Log pipeline start and capture initial metrics"""
        self.start_time = time.time()
        self.metrics["start_time"] = datetime.now().isoformat()
        
        # Capture system metrics
        self.metrics["system_metrics"]["start"] = self.get_system_metrics()
        
        self.logger.info(f"🚀 Pipeline {self.pipeline_name} started")
        self.log_structured("pipeline_start", self.metrics)
    
    def end_pipeline(self, status="success", error=None):
        """Log pipeline completion with final metrics"""
        end_time = time.time()
        self.metrics.update({
            "end_time": datetime.now().isoformat(),
            "duration_seconds": round(end_time - self.start_time, 2),
            "status": status,
            "system_metrics": {
                **self.metrics["system_metrics"],
                "end": self.get_system_metrics()
            }
        })
        
        if error:
            self.metrics["errors"].append(str(error))
        
        status_emoji = "✅" if status == "success" else "❌"
        self.logger.info(
            f"{status_emoji} Pipeline {self.pipeline_name} completed: {status} "
            f"({self.metrics['duration_seconds']}s)"
        )
        
        self.log_structured("pipeline_end", self.metrics)
    
    def log_record_count(self, table_name, count):
        """Log record counts for monitoring"""
        self.metrics["records_processed"] += count
        self.logger.info(f"📊 Processed {count} records from {table_name}")
        
        self.log_structured("record_count", {
            "table_name": table_name,
            "count": count,
            "total_processed": self.metrics["records_processed"]
        })
    
    def log_warning(self, message):
        """Log warnings for monitoring"""
        self.metrics["warnings"].append(message)
        self.logger.warning(f"⚠️ {message}")
        
        self.log_structured("warning", {"message": message})
    
    def log_error(self, error, context=None):
        """Log errors with context"""
        error_msg = str(error)
        self.metrics["errors"].append(error_msg)
        
        self.logger.error(f"❌ Error: {error_msg}")
        if context:
            self.logger.error(f"Context: {context}")
        
        self.log_structured("error", {
            "error": error_msg,
            "context": context
        })
    
    def get_system_metrics(self):
        """Capture system performance metrics"""
        try:
            return {
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_usage": psutil.disk_usage('/').percent,
                "docker_containers": len(docker.from_env().containers.list())
            }
        except Exception as e:
            return {"error": str(e)}
    
    def log_structured(self, event_type, data):
        """Log structured data for monitoring tools"""
        structured_log = {
            "timestamp": datetime.now().isoformat(),
            "pipeline": self.pipeline_name,
            "event_type": event_type,
            "data": data
        }
        
        # Write to JSON log file
        with open(self.log_dir / f"{self.pipeline_name}.json", "a") as f:
            f.write(json.dumps(structured_log) + "\n")
```

### Step 2: Pipeline Wrapper with Monitoring

```python
# File: monitoring/monitored_pipeline.py

import subprocess
import sys
from pathlib import Path
from .pipeline_logger import PipelineLogger

class MonitoredPipeline:
    def __init__(self, config_file, pipeline_name=None):
        self.config_file = Path(config_file)
        self.pipeline_name = pipeline_name or self.config_file.stem
        self.logger = PipelineLogger(self.pipeline_name)
    
    def run(self):
        """Run pipeline with comprehensive monitoring"""
        try:
            self.logger.start_pipeline()
            
            # Pre-flight checks
            self.run_preflight_checks()
            
            # Run the actual pipeline
            result = self.run_airbridge_pipeline()
            
            # Post-run analysis
            self.analyze_results()
            
            self.logger.end_pipeline("success")
            return True
            
        except Exception as e:
            self.logger.log_error(e, "Pipeline execution failed")
            self.logger.end_pipeline("failed", e)
            return False
    
    def run_preflight_checks(self):
        """Run health checks before pipeline execution"""
        self.logger.logger.info("🔍 Running preflight checks...")
        
        # Check Docker
        try:
            subprocess.run(["docker", "ps"], check=True, capture_output=True)
            self.logger.logger.info("✅ Docker is running")
        except subprocess.CalledProcessError:
            raise Exception("Docker is not running or accessible")
        
        # Check config file exists
        if not self.config_file.exists():
            raise Exception(f"Config file not found: {self.config_file}")
        
        # Check disk space
        import shutil
        total, used, free = shutil.disk_usage("/")
        free_gb = free // (1024**3)
        if free_gb < 1:  # Less than 1GB free
            self.logger.log_warning(f"Low disk space: {free_gb}GB free")
        
        self.logger.logger.info("✅ Preflight checks passed")
    
    def run_airbridge_pipeline(self):
        """Execute the actual Airbridge pipeline"""
        cmd = [
            sys.executable, "run.py", "-r", str(self.config_file.absolute())
        ]
        
        self.logger.logger.info(f"🔄 Executing: {' '.join(cmd)}")
        
        # Run with real-time output capture
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            cwd="src/airbridge"
        )
        
        # Monitor output in real-time
        for line in process.stdout:
            line = line.strip()
            if line:
                self.logger.logger.info(f"AIRBRIDGE: {line}")
                
                # Parse for record counts
                if "records" in line.lower() and "processed" in line.lower():
                    try:
                        # Extract record count from log line
                        # This depends on Airbridge's log format
                        count = self.extract_record_count(line)
                        if count:
                            self.logger.log_record_count("unknown_table", count)
                    except:
                        pass
        
        process.wait()
        
        if process.returncode != 0:
            raise Exception(f"Airbridge pipeline failed with code {process.returncode}")
        
        return process.returncode
    
    def extract_record_count(self, log_line):
        """Extract record count from Airbridge log line"""
        import re
        # Look for patterns like "processed 1234 records"
        match = re.search(r'processed\s+(\d+)\s+records', log_line.lower())
        if match:
            return int(match.group(1))
        return None
    
    def analyze_results(self):
        """Analyze pipeline results and log insights"""
        # This would analyze output files, check for expected data, etc.
        self.logger.logger.info("📊 Analyzing pipeline results...")
        
        # Example: Check output directory for files
        output_dir = Path("data") / self.pipeline_name
        if output_dir.exists():
            files = list(output_dir.glob("*.csv"))
            self.logger.logger.info(f"📁 Generated {len(files)} output files")
            
            # Log file sizes
            for file in files:
                size_mb = file.stat().st_size / (1024 * 1024)
                self.logger.logger.info(f"📄 {file.name}: {size_mb:.2f} MB")

# Usage example
if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python monitored_pipeline.py <config-file>")
        sys.exit(1)
    
    pipeline = MonitoredPipeline(sys.argv[1])
    success = pipeline.run()
    sys.exit(0 if success else 1)
```

### Step 3: Health Check Dashboard

Create a simple web dashboard to monitor pipeline status:

```python
# File: monitoring/dashboard.py

from flask import Flask, render_template, jsonify
import json
from pathlib import Path
from datetime import datetime, timedelta
import glob

app = Flask(__name__)

class PipelineDashboard:
    def __init__(self, log_dir="logs"):
        self.log_dir = Path(log_dir)
    
    def get_pipeline_status(self):
        """Get status of all pipelines"""
        pipelines = []
        
        # Find all pipeline log files
        for log_file in self.log_dir.glob("*.json"):
            pipeline_name = log_file.stem
            
            try:
                # Read last few log entries
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                
                if not lines:
                    continue
                
                # Parse the last entry
                last_entry = json.loads(lines[-1])
                
                # Find the last pipeline_end event
                pipeline_end = None
                for line in reversed(lines):
                    entry = json.loads(line)
                    if entry.get('event_type') == 'pipeline_end':
                        pipeline_end = entry
                        break
                
                status = {
                    'name': pipeline_name,
                    'last_run': last_entry.get('timestamp'),
                    'status': 'unknown',
                    'duration': None,
                    'records_processed': 0,
                    'errors': 0
                }
                
                if pipeline_end:
                    data = pipeline_end.get('data', {})
                    status.update({
                        'status': data.get('status', 'unknown'),
                        'duration': data.get('duration_seconds'),
                        'records_processed': data.get('records_processed', 0),
                        'errors': len(data.get('errors', []))
                    })
                
                pipelines.append(status)
                
            except Exception as e:
                print(f"Error reading {log_file}: {e}")
                continue
        
        return pipelines
    
    def get_pipeline_details(self, pipeline_name):
        """Get detailed information for a specific pipeline"""
        log_file = self.log_dir / f"{pipeline_name}.json"
        
        if not log_file.exists():
            return None
        
        entries = []
        with open(log_file, 'r') as f:
            for line in f:
                try:
                    entries.append(json.loads(line))
                except:
                    continue
        
        return entries

dashboard = PipelineDashboard()

@app.route('/')
def index():
    """Main dashboard page"""
    pipelines = dashboard.get_pipeline_status()
    return render_template('dashboard.html', pipelines=pipelines)

@app.route('/api/pipelines')
def api_pipelines():
    """API endpoint for pipeline status"""
    return jsonify(dashboard.get_pipeline_status())

@app.route('/api/pipeline/<name>')
def api_pipeline_details(name):
    """API endpoint for specific pipeline details"""
    details = dashboard.get_pipeline_details(name)
    if details is None:
        return jsonify({'error': 'Pipeline not found'}), 404
    return jsonify(details)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)
```

### Step 4: Alerting Setup

```python
# File: monitoring/alerting.py

import smtplib
import requests
import json
from email.mime.text import MIMEText
from datetime import datetime

class AlertManager:
    def __init__(self, config):
        self.config = config
    
    def send_alert(self, pipeline_name, status, error=None, metrics=None):
        """Send alert via configured channels"""
        
        message = self.format_alert_message(pipeline_name, status, error, metrics)
        
        # Send via email
        if self.config.get('email'):
            self.send_email_alert(message)
        
        # Send via Slack
        if self.config.get('slack'):
            self.send_slack_alert(message)
        
        # Send via webhook
        if self.config.get('webhook'):
            self.send_webhook_alert(pipeline_name, status, error, metrics)
    
    def format_alert_message(self, pipeline_name, status, error, metrics):
        """Format alert message"""
        emoji = "🚨" if status == "failed" else "✅"
        
        message = f"{emoji} Pipeline Alert: {pipeline_name}\n"
        message += f"Status: {status.upper()}\n"
        message += f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        if metrics:
            message += f"Duration: {metrics.get('duration_seconds', 'N/A')}s\n"
            message += f"Records: {metrics.get('records_processed', 'N/A')}\n"
        
        if error:
            message += f"\nError: {error}\n"
        
        return message
    
    def send_email_alert(self, message):
        """Send email alert"""
        try:
            email_config = self.config['email']
            
            msg = MIMEText(message)
            msg['Subject'] = 'Airbridge Pipeline Alert'
            msg['From'] = email_config['from']
            msg['To'] = email_config['to']
            
            server = smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port'])
            if email_config.get('use_tls'):
                server.starttls()
            
            if email_config.get('username'):
                server.login(email_config['username'], email_config['password'])
            
            server.send_message(msg)
            server.quit()
            
        except Exception as e:
            print(f"Failed to send email alert: {e}")
    
    def send_slack_alert(self, message):
        """Send Slack alert"""
        try:
            slack_config = self.config['slack']
            
            payload = {
                'text': message,
                'channel': slack_config.get('channel', '#alerts'),
                'username': 'Airbridge Monitor'
            }
            
            response = requests.post(
                slack_config['webhook_url'],
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            
        except Exception as e:
            print(f"Failed to send Slack alert: {e}")
    
    def send_webhook_alert(self, pipeline_name, status, error, metrics):
        """Send webhook alert"""
        try:
            webhook_config = self.config['webhook']
            
            payload = {
                'pipeline_name': pipeline_name,
                'status': status,
                'timestamp': datetime.now().isoformat(),
                'error': error,
                'metrics': metrics
            }
            
            response = requests.post(
                webhook_config['url'],
                json=payload,
                headers=webhook_config.get('headers', {}),
                timeout=10
            )
            response.raise_for_status()
            
        except Exception as e:
            print(f"Failed to send webhook alert: {e}")

# Example usage
if __name__ == "__main__":
    # Example configuration
    alert_config = {
        'email': {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'use_tls': True,
            'from': 'alerts@yourcompany.com',
            'to': 'admin@yourcompany.com',
            'username': 'alerts@yourcompany.com',
            'password': 'your-app-password'
        },
        'slack': {
            'webhook_url': 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK',
            'channel': '#data-alerts'
        }
    }
    
    alerter = AlertManager(alert_config)
    alerter.send_alert(
        'test-pipeline',
        'failed',
        'Connection timeout to database',
        {'duration_seconds': 45, 'records_processed': 0}
    )
```

### Step 5: Automated Monitoring Script

```bash
#!/bin/bash
# File: scripts/monitor-pipelines.sh

# Pipeline monitoring automation script

LOG_DIR="logs"
ALERT_CONFIG="monitoring/alert-config.json"
HEALTH_CHECK_INTERVAL=300  # 5 minutes

echo "🔍 Starting pipeline monitoring..."

while true; do
    echo "$(date): Checking pipeline health..."
    
    # Check for recent failures
    find "$LOG_DIR" -name "*.json" -mmin -60 | while read log_file; do
        pipeline_name=$(basename "$log_file" .json)
        
        # Check for recent failures
        if tail -10 "$log_file" | grep -q '"status": "failed"'; then
            echo "🚨 Failure detected in $pipeline_name"
            
            # Extract error details
            error=$(tail -10 "$log_file" | grep -o '"error": "[^"]*"' | head -1)
            
            # Send alert
            python monitoring/alerting.py "$pipeline_name" "failed" "$error"
        fi
        
        # Check for stale pipelines (no runs in 24 hours)
        if [ $(find "$log_file" -mmin +1440 | wc -l) -gt 0 ]; then
            echo "⚠️ Stale pipeline detected: $pipeline_name"
            python monitoring/alerting.py "$pipeline_name" "stale" "No runs in 24 hours"
        fi
    done
    
    # Check system resources
    disk_usage=$(df / | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ "$disk_usage" -gt 90 ]; then
        echo "🚨 High disk usage: ${disk_usage}%"
        python monitoring/alerting.py "system" "warning" "High disk usage: ${disk_usage}%"
    fi
    
    # Check Docker
    if ! docker ps > /dev/null 2>&1; then
        echo "🚨 Docker is not responding"
        python monitoring/alerting.py "system" "failed" "Docker is not responding"
    fi
    
    echo "$(date): Health check completed"
    sleep $HEALTH_CHECK_INTERVAL
done
```

## Quick Setup Commands

### 1. Install Dependencies

```bash
pip install flask psutil docker requests
```

### 2. Create Monitoring Structure

```bash
mkdir -p monitoring/{templates,static}
mkdir -p logs
mkdir -p scripts
```

### 3. Run Your First Monitored Pipeline

```bash
# Instead of: python run.py -r config.json
# Use: 
python monitoring/monitored_pipeline.py config/your-pipeline.json
```

### 4. Start Dashboard

```bash
python monitoring/dashboard.py
# Visit: http://localhost:8080
```

### 5. Start Monitoring

```bash
chmod +x scripts/monitor-pipelines.sh
./scripts/monitor-pipelines.sh &
```

## Integration with Railway

To monitor your Railway-deployed pipelines:

```python
# File: monitoring/railway_monitor.py

import os
import requests
from datetime import datetime

class RailwayMonitor:
    def __init__(self):
        self.railway_token = os.getenv('RAILWAY_TOKEN')
        self.project_id = os.getenv('RAILWAY_PROJECT_ID')
    
    def get_deployment_status(self):
        """Get current deployment status from Railway"""
        headers = {
            'Authorization': f'Bearer {self.railway_token}',
            'Content-Type': 'application/json'
        }
        
        url = f"https://backboard.railway.app/graphql"
        query = """
        query {
            project(id: "%s") {
                deployments {
                    edges {
                        node {
                            id
                            status
                            createdAt
                            url
                        }
                    }
                }
            }
        }
        """ % self.project_id
        
        response = requests.post(url, json={'query': query}, headers=headers)
        return response.json()
    
    def check_app_health(self, url):
        """Check if the deployed app is responding"""
        try:
            response = requests.get(f"{url}/health", timeout=10)
            return response.status_code == 200
        except:
            return False

# Usage in your monitoring script
railway_monitor = RailwayMonitor()
status = railway_monitor.get_deployment_status()
health = railway_monitor.check_app_health("https://your-app.railway.app")
```

## Next Steps

1. **[Set up your first monitored pipeline](../examples/01-popular-integrations.md)**
2. **[Configure alerting](../troubleshooting/01-common-issues.md)**
3. **[Learn about data quality monitoring](./03-data-quality-checks.md)**
4. **[Implement automated recovery](./04-automated-recovery.md)**

## Monitoring Checklist

- [ ] Enhanced logging implemented
- [ ] Health checks configured  
- [ ] Dashboard running
- [ ] Alerting channels set up
- [ ] System resource monitoring active
- [ ] Pipeline status tracking working
- [ ] Data quality checks in place
- [ ] Automated monitoring script running

🎯 **Goal**: Never be surprised by a pipeline failure again! 