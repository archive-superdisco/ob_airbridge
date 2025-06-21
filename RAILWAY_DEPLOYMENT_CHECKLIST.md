# Railway Deployment Checklist

## Pre-Deployment Setup
- [ ] Ensure all dependencies are properly listed in requirements.txt or pyproject.toml
- [ ] Test application locally first before deploying
- [ ] Fix all import errors (use relative imports like `from .module import something`)
- [ ] Verify Python path is correct for src/ layout projects

## Railway Configuration Files

### railway.toml
```toml
[build]
builder = "RAILPACK"

[deploy]
healthcheckPath = "/health"
healthcheckTimeout = 300
restartPolicyType = "ON_FAILURE"
restartPolicyMaxRetries = 10
startCommand = "python start.py"

[[services]]
name = "your-service-name"
source = "."
```

### Procfile
```
web: python start.py
```

### .python-version
```
3.11
```

## Essential Files for Python Projects

### start.py (for src/ layout)
```python
#!/usr/bin/env python3
import sys
import os

# Add src directory to Python path
src_path = os.path.join(os.path.dirname(__file__), 'src')
if src_path not in sys.path:
    sys.path.insert(0, src_path)

# Import and run your main application
from your_package.main_module import main_function

if __name__ == '__main__':
    main_function()
```

## Deployment Workflow (CRITICAL ORDER)

1. **Fix Local Issues First**
   - [ ] Install dependencies: `pip install -r requirements.txt`
   - [ ] Test locally: `python start.py`
   - [ ] Fix all import errors
   - [ ] Verify all endpoints work

2. **GitHub Push (MANDATORY)**
   - [ ] `git add .`
   - [ ] `git commit -m "Railway deployment fix"`
   - [ ] `git push origin main`
   - [ ] ⚠️ Railway reads from GitHub, NOT local files!

3. **Railway Deployment**
   - [ ] `railway up --detach`
   - [ ] Monitor with `railway logs`
   - [ ] Check status with `railway status`
   - [ ] Test endpoints with curl

## Common Pitfalls to Avoid

### ❌ Don't Do This:
- Don't test Railway deployment without pushing to GitHub first
- Don't use absolute imports in src/ layout projects
- Don't forget to remove Dockerfile if using Railpack
- Don't skip local testing
- Don't use `railway up` without `--detach` for production

### ✅ Do This:
- Always push to GitHub before Railway deployment
- Use relative imports: `from .module import something`
- Test locally first with exact same start command
- Use proper Python path setup for src/ layouts
- Monitor logs continuously during deployment

## Debugging Steps

1. **If deployment fails:**
   - [ ] Check `railway logs` for errors
   - [ ] Verify GitHub has latest code
   - [ ] Test locally with same start command
   - [ ] Check import paths

2. **If app doesn't start:**
   - [ ] Verify dependencies in requirements.txt
   - [ ] Check Python path setup
   - [ ] Test health endpoint locally first

3. **If imports fail:**
   - [ ] Use relative imports in packages
   - [ ] Add proper Python path setup in start.py
   - [ ] Verify src/ structure is correct

4. **If getting 501 "Unsupported method" errors:**
   - [ ] Add `do_HEAD()` method to HTTP handler
   - [ ] Railway uses HEAD requests for health checks
   - [ ] HEAD method should mirror GET but without response body

5. **If HTML displays strange characters (encoding issues):**
   - [ ] Set Content-Type header to `text/html; charset=utf-8`
   - [ ] Add `<meta charset="UTF-8">` to HTML head
   - [ ] Ensure all text is properly encoded

## Environment Variables
- [ ] Set PYTHONPATH if needed: `railway variables set PYTHONPATH=/app/src`
- [ ] Add any required API keys or config variables

## Final Verification
- [ ] `curl https://your-app.railway.app/health`
- [ ] Test all critical endpoints
- [ ] Monitor logs for any runtime errors

## Notes
- Railway uses Railpack (Python buildpack) when no Dockerfile is present
- Railway reads code from GitHub repository, not local files
- Always test the exact start command locally first
- Use `--detach` flag for production deployments 