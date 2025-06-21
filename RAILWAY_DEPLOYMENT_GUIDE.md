# Railway Deployment Guide: Managing Both Repositories

## Current Status

You have **two repositories** that need to work together:

1. **🔄 ob_airbridge** - Data integration (currently deployed)
2. **📦 ob_bulkstash** - File transfer operations

**Current Railway Setup:**
- **Project**: "Airbridge (Openbridge)" 
- **Service**: Currently deploying from `ob_airbridge`
- **URL**: https://airbridge-production-e3b0.up.railway.app/

## Deployment Strategy Options

### Option 1: Separate Services (Recommended)

Deploy each repository as a separate service in the same Railway project.

#### Benefits:
- ✅ **Independent scaling** - Scale each service based on needs
- ✅ **Independent deployments** - Update one without affecting the other
- ✅ **Clear separation** - Easier to debug and maintain
- ✅ **Resource optimization** - Different resource allocation per service

#### Implementation:

```bash
# Step 1: Add Bulkstash as a new service
railway service create ob_bulkstash

# Step 2: Link the new service to the bulkstash repository
railway link --service ob_bulkstash

# Step 3: Set up environment variables for each service
railway variables set --service airbridge AIRBRIDGE_ENV=production
railway variables set --service ob_bulkstash BULKSTASH_ENV=production
```

### Option 2: Mono-Repository (Advanced)

Combine both repositories into a single repository with multiple services.

#### Benefits:
- ✅ **Single repository** to manage
- ✅ **Shared configuration** and utilities
- ✅ **Coordinated deployments**

#### Drawbacks:
- ❌ **More complex** setup and maintenance
- ❌ **Coupled deployments** - Changes affect both services

## Recommended Implementation: Option 1

Let's implement the separate services approach:

### Step 1: Current Service (ob_airbridge)

Your current service is working. Let's document its configuration:

```toml
# railway.toml (current)
[build]
builder = "RAILPACK"

[deploy]
startCommand = "python start.py"
```

```python
# start.py (current)
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from airbridge.web_server import run_server

if __name__ == "__main__":
    run_server()
```

### Step 2: Add Bulkstash Service

#### 2.1 Create the Service

```bash
# Navigate to your workspace
cd /Users/rdmtv.ch2/app-airbridge

# Create new service in Railway
railway service create ob_bulkstash

# Get the service list to confirm
railway service list
```

#### 2.2 Clone and Set Up Bulkstash Repository

```bash
# Clone bulkstash in a separate directory
cd ..
git clone https://github.com/superdisco-main/ob_bulkstash.git
cd ob_bulkstash

# Link to the new Railway service
railway link --service ob_bulkstash

# Deploy bulkstash
railway up
```

#### 2.3 Configure Bulkstash for Railway

The bulkstash repository uses Docker, so it should work with Railway's Docker builder:

```dockerfile
# Dockerfile (already exists in ob_bulkstash)
FROM openbridge/ob_bulkstash:latest
# ... existing configuration
```

### Step 3: Service Communication

Since both services will be in the same Railway project, they can communicate:

#### 3.1 Internal URLs

```bash
# Each service gets an internal URL
# ob_airbridge: airbridge.railway.internal
# ob_bulkstash: ob-bulkstash.railway.internal
```

#### 3.2 Orchestration Service (Optional)

Create a third service for orchestrating both:

```python
# orchestrator/main.py
import requests
import json
import logging
from datetime import datetime

class PipelineOrchestrator:
    def __init__(self):
        self.airbridge_url = "https://airbridge.railway.internal"
        self.bulkstash_url = "https://ob-bulkstash.railway.internal"
    
    def run_pipeline(self, pipeline_config):
        """Run complete data pipeline"""
        try:
            # Step 1: Trigger Airbridge sync
            airbridge_response = requests.post(
                f"{self.airbridge_url}/api/sync",
                json=pipeline_config["airbridge"]
            )
            
            if airbridge_response.status_code == 200:
                # Step 2: Trigger Bulkstash transfer
                bulkstash_response = requests.post(
                    f"{self.bulkstash_url}/api/transfer",
                    json=pipeline_config["bulkstash"]
                )
                
                return {
                    "success": True,
                    "airbridge": airbridge_response.json(),
                    "bulkstash": bulkstash_response.json()
                }
            else:
                return {
                    "success": False,
                    "error": "Airbridge sync failed"
                }
                
        except Exception as e:
            logging.error(f"Pipeline failed: {e}")
            return {"success": False, "error": str(e)}

# Flask API for the orchestrator
from flask import Flask, request, jsonify

app = Flask(__name__)
orchestrator = PipelineOrchestrator()

@app.route("/api/run-pipeline", methods=["POST"])
def run_pipeline():
    config = request.json
    result = orchestrator.run_pipeline(config)
    return jsonify(result)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
```

## Environment Variables Management

### Shared Variables (Project Level)

```bash
# Set project-wide variables
railway variables set DATABASE_URL="postgresql://..."
railway variables set REDIS_URL="redis://..."
railway variables set ENVIRONMENT="production"
```

### Service-Specific Variables

```bash
# Airbridge service variables
railway variables set --service airbridge AIRBRIDGE_CONFIG_PATH="/app/configs"
railway variables set --service airbridge AIRBRIDGE_LOG_LEVEL="INFO"

# Bulkstash service variables  
railway variables set --service ob_bulkstash RCLONE_CONFIG="/app/rclone.conf"
railway variables set --service ob_bulkstash BULKSTASH_LOG_LEVEL="INFO"
```

## Deployment Workflow

### Daily Development Workflow

```bash
# 1. Work on airbridge
cd /Users/rdmtv.ch2/app-airbridge
# Make changes
git add .
git commit -m "feat: add new connector"
git push origin main
# Railway auto-deploys airbridge service

# 2. Work on bulkstash  
cd ../ob_bulkstash
# Make changes
git add .
git commit -m "feat: add new transfer method"
git push origin main
# Railway auto-deploys bulkstash service
```

### Coordinated Deployments

For changes that affect both services:

```bash
#!/bin/bash
# deploy-both.sh

echo "🚀 Deploying both services..."

# Deploy Airbridge first
echo "📊 Deploying Airbridge..."
cd /Users/rdmtv.ch2/app-airbridge
git push origin main

# Wait for deployment
echo "⏳ Waiting for Airbridge deployment..."
railway status --service airbridge --wait

# Deploy Bulkstash
echo "📦 Deploying Bulkstash..."
cd ../ob_bulkstash  
git push origin main

# Wait for deployment
echo "⏳ Waiting for Bulkstash deployment..."
railway status --service ob_bulkstash --wait

echo "✅ Both services deployed successfully!"

# Test integration
echo "🔍 Testing integration..."
curl -f https://airbridge-production-e3b0.up.railway.app/health
curl -f https://bulkstash-production-xxxx.up.railway.app/health

echo "🎉 Deployment complete!"
```

## Monitoring Setup

### Service Health Checks

```python
# health_checker.py
import requests
import time
import logging

services = {
    "airbridge": "https://airbridge-production-e3b0.up.railway.app",
    "bulkstash": "https://bulkstash-production-xxxx.up.railway.app"
}

def check_service_health():
    for service_name, url in services.items():
        try:
            response = requests.get(f"{url}/health", timeout=10)
            if response.status_code == 200:
                logging.info(f"✅ {service_name}: Healthy")
            else:
                logging.warning(f"⚠️ {service_name}: Unhealthy ({response.status_code})")
        except Exception as e:
            logging.error(f"❌ {service_name}: Failed ({e})")

if __name__ == "__main__":
    while True:
        check_service_health()
        time.sleep(60)  # Check every minute
```

### Railway CLI Monitoring

```bash
# Monitor both services
railway logs --service airbridge --tail &
railway logs --service ob_bulkstash --tail &

# Check status
railway status --service airbridge
railway status --service ob_bulkstash
```

## Cost Optimization

### Resource Allocation

```bash
# Set appropriate resources for each service
railway variables set --service airbridge RAILWAY_MEMORY_LIMIT="512MB"
railway variables set --service ob_bulkstash RAILWAY_MEMORY_LIMIT="1GB"
```

### Sleep Configuration

```bash
# Configure services to sleep when not in use
railway variables set --service airbridge RAILWAY_SLEEP_TIMEOUT="3600"
railway variables set --service ob_bulkstash RAILWAY_SLEEP_TIMEOUT="1800"
```

## Troubleshooting

### Common Issues

#### 1. Service Communication
```bash
# Test internal communication
railway run --service airbridge curl https://ob-bulkstash.railway.internal/health
```

#### 2. Environment Variables
```bash
# Check variables are set correctly
railway variables --service airbridge
railway variables --service ob_bulkstash
```

#### 3. Deployment Failures
```bash
# Check build logs
railway logs --service airbridge --deployment
railway logs --service ob_bulkstash --deployment
```

## Next Steps

1. **Implement Option 1** (Separate Services)
2. **Set up monitoring** for both services
3. **Create orchestration** if needed
4. **Test integration** thoroughly
5. **Document workflows** for your team

---

**🚀 Ready to implement? Let's start with creating the bulkstash service!** 