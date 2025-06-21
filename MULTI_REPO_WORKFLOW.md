# Multi-Repository Workflow for Railway Deployment

## Repository Structure

### Current Setup
- **Primary Repository**: `https://github.com/superdisco-main/airbridge.git` (origin)
  - Your customized version with Railway deployment configurations
  - Contains: Railway-specific fixes, web server enhancements, deployment configs
  
- **Reference Repository**: `https://github.com/superdisco-main/ob_airbridge.git` (upstream)
  - Original Openbridge Airbridge repository
  - Contains: Latest upstream features, original architecture

### Railway Configuration
- **Project**: Airbridge (Openbridge)
- **Environment**: production
- **Service**: airbridge
- **Deployment Source**: Primary repository (origin)

## Workflow Commands

### 1. Daily Development Workflow

```bash
# Check current status
git status
railway status

# Pull latest changes from your repo
git pull origin main

# Check for upstream updates
git fetch upstream
git log --oneline HEAD..upstream/main  # See what's new upstream

# Make your changes
# ... edit files ...

# Test locally
python start.py

# Commit and push (triggers Railway deployment)
git add .
git commit -m "feat: your changes"
git push origin main

# Verify deployment
railway logs
```

### 2. Syncing with Upstream (Original Repository)

```bash
# Fetch latest upstream changes
git fetch upstream

# Compare differences
git diff HEAD upstream/main

# View specific file differences
git diff HEAD upstream/main -- src/airbridge/run.py

# Merge upstream changes (if needed)
git merge upstream/main
# OR cherry-pick specific commits
git cherry-pick <commit-hash>

# Push merged changes
git push origin main
```

### 3. Railway Deployment Management

```bash
# Check deployment status
railway status
railway logs

# Force redeploy (if needed)
railway redeploy

# Switch Railway to different repository (if needed)
railway link  # Follow prompts to change repo connection
```

### 4. Comparing Repositories

```bash
# List all branches from both repos
git branch -a

# Compare file structures
git diff --name-only HEAD upstream/main

# Compare specific files
git diff HEAD upstream/main -- pyproject.toml
git diff HEAD upstream/main -- src/airbridge/
```

### 5. Emergency Procedures

#### Switch Railway to Original Repository
If you need to deploy the original repository:

```bash
# In Railway dashboard or CLI
railway link https://github.com/superdisco-main/ob_airbridge.git
```

#### Rollback Deployment
```bash
# View deployment history
railway deployments

# Rollback to previous deployment
railway rollback <deployment-id>
```

## Key Differences Between Repositories

### Your Repository (airbridge) Contains:
- ✅ Railway deployment configurations (`railway.toml`, `Procfile`)
- ✅ Web server with HEAD method support
- ✅ UTF-8 encoding fixes
- ✅ Python path fixes for src/ layout
- ✅ `start.py` wrapper script
- ✅ Deployment documentation

### Original Repository (ob_airbridge) Contains:
- 🔄 Latest upstream features
- 🔄 Original architecture
- 🔄 Poetry-based dependency management
- 🔄 Potential new connectors/sources

## Best Practices

### 1. Commit Message Convention
```bash
git commit -m "feat: add new feature"
git commit -m "fix: resolve deployment issue"
git commit -m "sync: merge upstream changes"
git commit -m "deploy: update Railway configuration"
```

### 2. Branch Strategy
- `main`: Production-ready code (deployed to Railway)
- `upstream-sync`: For testing upstream merges
- `feature/*`: For new features

### 3. Testing Before Deployment
```bash
# Always test locally first
python start.py
# Visit http://localhost:8000

# Check all endpoints
curl http://localhost:8000/health
curl http://localhost:8000/status
curl -I http://localhost:8000/  # Test HEAD method
```

### 4. Monitoring Deployment
```bash
# After pushing to main, monitor deployment
railway logs --follow

# Check deployment URL
echo "https://airbridge-production-e3b0.up.railway.app/"
```

## Troubleshooting

### Railway Not Deploying
1. Check Railway dashboard for build errors
2. Verify `railway.toml` configuration
3. Check GitHub webhook connection
4. Force redeploy: `railway redeploy`

### Import Errors After Upstream Sync
1. Check Python path in `start.py`
2. Verify relative imports in `src/airbridge/`
3. Update `pyproject.toml` if dependencies changed

### Deployment URL Not Working
1. Check Railway service status
2. Verify web server is binding to correct port
3. Check for HEAD method support in web server

## Repository Switching Commands

### Deploy Original Repository
```bash
# Option 1: Change Railway connection
railway link https://github.com/superdisco-main/ob_airbridge.git

# Option 2: Merge original into current
git fetch upstream
git reset --hard upstream/main
git push origin main --force-with-lease
```

### Return to Custom Repository
```bash
# If you switched Railway connection
railway link https://github.com/superdisco-main/airbridge.git

# If you reset to upstream
git reset --hard origin/main
git push origin main --force-with-lease
```

## Current Status

- ✅ Both repositories configured as remotes
- ✅ Railway connected to custom repository (airbridge)
- ✅ Deployment working at: https://airbridge-production-e3b0.up.railway.app/
- ✅ Local development environment ready
- ✅ Multi-repository workflow established 