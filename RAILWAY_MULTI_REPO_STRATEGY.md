# Railway Multi-Repository Deployment Strategy

## Overview

You now have **two repositories** that need to work together:

1. **ob_airbridge** - The core Airbridge data integration tool
2. **ob_bulkstash** - Additional bulk data operations (needs investigation)

Since Railway can only deploy from **one repository at a time**, we need a strategic approach to manage both.

## 🏗️ Current Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        RAILWAY PROJECT                      │
│                  "Airbridge (Openbridge)"                   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │   ob_airbridge  │    │  ob_bulkstash   │                │
│  │                 │    │                 │                │
│  │ • Core tool     │    │ • Bulk ops?     │                │
│  │ • Web interface │    │ • Extensions?   │                │
│  │ • Connectors    │    │ • Utils?        │                │
│  └─────────────────┘    └─────────────────┘                │
│           │                       │                        │
│           └───────────┬───────────┘                        │
│                       │                                    │
│              ┌─────────────────┐                           │
│              │  RAILWAY DEPLOY │                           │
│              │                 │                           │
│              │ • Single source │                           │
│              │ • Combined app  │                           │
│              └─────────────────┘                           │
└─────────────────────────────────────────────────────────────┘
```

## 🎯 Recommended Strategy: Monorepo Approach

### Step 1: Investigate ob_bulkstash

First, let's understand what `ob_bulkstash` contains:

```bash
# Clone and examine the second repository
git clone https://github.com/superdisco-main/ob_bulkstash.git /tmp/ob_bulkstash
cd /tmp/ob_bulkstash

# Examine structure
tree -L 3
ls -la
cat README.md

# Look for dependencies and connections to Airbridge
grep -r "airbridge" .
grep -r "bulk" ../app-airbridge/
```

### Step 2: Integration Options

Based on what we find, we have several options:

#### Option A: Submodule Integration
If `ob_bulkstash` is a complementary tool:

```bash
# Add as submodule to main repository
cd /Users/rdmtv.ch2/app-airbridge
git submodule add https://github.com/superdisco-main/ob_bulkstash.git modules/bulkstash

# Update .gitmodules
echo "
[submodule \"modules/bulkstash\"]
    path = modules/bulkstash
    url = https://github.com/superdisco-main/ob_bulkstash.git
    branch = main
" >> .gitmodules
```

#### Option B: Direct Integration
If it's utilities or extensions:

```bash
# Copy relevant parts into main repository
mkdir -p src/bulkstash
cp -r /tmp/ob_bulkstash/src/* src/bulkstash/

# Update imports and dependencies
# Merge requirements.txt files
# Update Railway configuration
```

#### Option C: Microservices Architecture
If they're separate applications:

```bash
# Deploy as separate Railway services
railway service create bulkstash
railway service create airbridge

# Configure service-to-service communication
# Set up shared environment variables
# Configure networking between services
```

### Step 3: Railway Configuration Updates

Depending on the integration approach:

#### For Monorepo (Options A & B):
```toml
# railway.toml
[build]
builder = "RAILPACK"

[deploy]
startCommand = "python start.py"
healthcheckPath = "/health"
healthcheckTimeout = 300
restartPolicyType = "ON_FAILURE"

[environments.production]
variables = { }

[environments.production.services.main]
source = "."
```

#### For Microservices (Option C):
```toml
# railway.toml for airbridge service
[build]
builder = "RAILPACK"

[deploy]
startCommand = "python start.py"

[environments.production.services.airbridge]
source = "."
variables = { BULKSTASH_URL = "${{bulkstash.RAILWAY_PUBLIC_DOMAIN}}" }

# Separate railway.toml for bulkstash service
[environments.production.services.bulkstash]
source = "."
variables = { AIRBRIDGE_URL = "${{airbridge.RAILWAY_PUBLIC_DOMAIN}}" }
```

## 🔄 Development Workflow

### Daily Development Process

```bash
# 1. Start your development session
cd /Users/rdmtv.ch2/app-airbridge
git status
railway status

# 2. Check both repositories for updates
git fetch origin
git status

# If using submodules:
git submodule update --remote

# 3. Make your changes
# Edit files...
# Test locally...

# 4. Commit and push changes
git add .
git commit -m "feat: your changes"
git push origin main

# 5. Monitor Railway deployment
railway logs --tail
```

### Synchronization Strategy

```bash
#!/bin/bash
# File: scripts/sync-repositories.sh

echo "🔄 Syncing Multi-Repository Setup"
echo "================================="

# Check current repository status
echo "📊 Current Repository Status:"
git status --porcelain

# Update submodules if they exist
if [ -f ".gitmodules" ]; then
    echo "📦 Updating submodules..."
    git submodule update --remote --merge
fi

# Check for updates in related repositories
echo "🔍 Checking for updates..."
git fetch origin
UPDATES=$(git log HEAD..origin/main --oneline)

if [ -n "$UPDATES" ]; then
    echo "🆕 Updates available:"
    echo "$UPDATES"
    
    read -p "Pull updates? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git pull origin main
    fi
fi

# Check Railway deployment status
echo "🚂 Railway Status:"
railway status

echo "✅ Sync complete"
```

## 🚀 Deployment Strategies

### Strategy 1: Single Service Deployment

**Current Setup** - Deploy everything as one application:

```bash
# Current workflow
git add .
git commit -m "update: changes"
git push origin main
# Railway automatically deploys
```

**Pros:**
- ✅ Simple deployment
- ✅ Single URL to manage
- ✅ Shared resources

**Cons:**
- ❌ Everything deploys together
- ❌ Harder to scale independently
- ❌ Single point of failure

### Strategy 2: Multi-Service Deployment

**New Setup** - Deploy as separate Railway services:

```bash
# Deploy airbridge service
railway service use airbridge
git subtree push --prefix=src/airbridge railway-airbridge main

# Deploy bulkstash service  
railway service use bulkstash
git subtree push --prefix=modules/bulkstash railway-bulkstash main
```

**Pros:**
- ✅ Independent scaling
- ✅ Separate deployment cycles
- ✅ Better fault isolation

**Cons:**
- ❌ More complex setup
- ❌ Need service communication
- ❌ Multiple URLs to manage

### Strategy 3: Hybrid Approach

**Recommended** - Main service + background workers:

```bash
# Main web service (Airbridge + interface)
railway service use main
# Background service (Bulk operations)  
railway service use worker
```

## 🔧 Implementation Steps

### Phase 1: Investigation (Next 30 minutes)

```bash
# 1. Clone and examine ob_bulkstash
git clone https://github.com/superdisco-main/ob_bulkstash.git /tmp/examine-bulkstash
cd /tmp/examine-bulkstash

# 2. Document findings
echo "# ob_bulkstash Analysis" > ../app-airbridge/BULKSTASH_ANALYSIS.md
echo "## Repository Structure" >> ../app-airbridge/BULKSTASH_ANALYSIS.md
tree -L 3 >> ../app-airbridge/BULKSTASH_ANALYSIS.md

echo "## Dependencies" >> ../app-airbridge/BULKSTASH_ANALYSIS.md
if [ -f "requirements.txt" ]; then
    cat requirements.txt >> ../app-airbridge/BULKSTASH_ANALYSIS.md
fi

echo "## README Content" >> ../app-airbridge/BULKSTASH_ANALYSIS.md
if [ -f "README.md" ]; then
    cat README.md >> ../app-airbridge/BULKSTASH_ANALYSIS.md
fi

# 3. Look for integration points
grep -r "airbridge\|bulk" . >> ../app-airbridge/BULKSTASH_ANALYSIS.md
```

### Phase 2: Integration Planning (Next 1 hour)

Based on investigation results, choose integration approach and create:

1. **Integration plan document**
2. **Updated Railway configuration**
3. **Deployment scripts**
4. **Testing procedures**

### Phase 3: Implementation (Next 2-4 hours)

1. **Implement chosen integration**
2. **Update deployment configuration**
3. **Test locally**
4. **Deploy to Railway**
5. **Verify functionality**

## 🧪 Testing Strategy

### Local Testing

```bash
# Test individual components
cd src/airbridge
python -m pytest tests/

# Test integration
cd modules/bulkstash  
python -m pytest tests/

# Test combined functionality
cd /Users/rdmtv.ch2/app-airbridge
python test_integration.py
```

### Railway Testing

```bash
# Deploy to staging first (if available)
railway environment use staging
git push origin staging

# Test endpoints
curl https://your-staging-app.railway.app/health
curl https://your-staging-app.railway.app/bulkstash/health

# Promote to production
railway environment use production
git push origin main
```

## 📊 Monitoring & Maintenance

### Health Checks

```python
# File: src/health_check.py

import requests
import subprocess
import json
from datetime import datetime

def check_airbridge_health():
    """Check if Airbridge components are healthy"""
    try:
        # Check if Docker is available
        subprocess.run(['docker', 'ps'], check=True, capture_output=True)
        
        # Check if web interface is responding
        response = requests.get('http://localhost:5000/health', timeout=5)
        response.raise_for_status()
        
        return {'status': 'healthy', 'timestamp': datetime.now().isoformat()}
    except Exception as e:
        return {'status': 'unhealthy', 'error': str(e), 'timestamp': datetime.now().isoformat()}

def check_bulkstash_health():
    """Check if Bulkstash components are healthy"""
    try:
        # Add specific bulkstash health checks here
        # This depends on what we find in the investigation
        
        return {'status': 'healthy', 'timestamp': datetime.now().isoformat()}
    except Exception as e:
        return {'status': 'unhealthy', 'error': str(e), 'timestamp': datetime.now().isoformat()}

def full_health_check():
    """Complete system health check"""
    return {
        'airbridge': check_airbridge_health(),
        'bulkstash': check_bulkstash_health(),
        'overall': 'healthy'  # Logic to determine overall health
    }

if __name__ == "__main__":
    health = full_health_check()
    print(json.dumps(health, indent=2))
```

### Automated Monitoring

```bash
#!/bin/bash
# File: scripts/monitor-deployment.sh

RAILWAY_URL="https://airbridge-production-e3b0.up.railway.app"

echo "🔍 Monitoring Deployment"
echo "======================="

# Check main service health
echo "🏥 Health Check:"
HEALTH=$(curl -s "$RAILWAY_URL/health" | jq -r '.status // "unknown"')
echo "   Status: $HEALTH"

# Check response time
echo "⏱️  Response Time:"
TIME=$(curl -w "%{time_total}" -s -o /dev/null "$RAILWAY_URL/")
echo "   Time: ${TIME}s"

# Check logs for errors
echo "📋 Recent Errors:"
railway logs --tail 50 | grep -i "error\|exception\|failed" | tail -5

# Check resource usage
echo "💾 Resource Usage:"
railway ps

echo "✅ Monitoring complete"
```

## 🎯 Next Steps

1. **Immediate (Today):**
   - [ ] Investigate `ob_bulkstash` repository
   - [ ] Document findings
   - [ ] Choose integration strategy

2. **Short-term (This Week):**
   - [ ] Implement chosen integration
   - [ ] Update Railway configuration
   - [ ] Test deployment
   - [ ] Update documentation

3. **Long-term (Ongoing):**
   - [ ] Set up monitoring
   - [ ] Optimize performance
   - [ ] Add more connectors
   - [ ] Improve user interface

## 🚨 Important Notes

- **Railway Limitation**: Only one repository can be deployed per service
- **Git Strategy**: Consider using Git subtrees or submodules for multi-repo management  
- **Environment Variables**: Share secrets between services using Railway's variable sharing
- **Networking**: Services can communicate via internal URLs in Railway
- **Scaling**: Consider splitting into multiple services if resource usage becomes an issue

## 📞 Decision Points

Before proceeding, we need to answer:

1. **What is ob_bulkstash?** (Investigation needed)
2. **How do they relate?** (Dependencies, integration points)
3. **Deployment strategy?** (Monorepo vs Microservices)
4. **Resource requirements?** (Single service vs multiple services)

Let's start with the investigation phase! 🕵️‍♂️ 