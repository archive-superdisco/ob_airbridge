# Sync Strategy: Keeping Airbridge Updated with Airbyte

## The Core Challenge

**Airbyte evolves rapidly** - new connectors, updated configurations, breaking changes happen frequently. Since Airbridge uses Airbyte's Docker containers directly, you need a strategy to:

1. 🔄 **Stay current** with connector updates
2. 🛡️ **Avoid breaking** existing pipelines
3. 📊 **Track changes** that affect your workflows
4. 🚀 **Deploy updates** safely

## Sync Strategy Framework

### 1. Three-Tier Update Approach

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   DEVELOPMENT   │    │     STAGING     │    │   PRODUCTION    │
│                 │    │                 │    │                 │
│ • Latest images │    │ • Tested images │    │ • Stable images │
│ • Daily updates │    │ • Weekly tests  │    │ • Monthly/Qtrly │
│ • Break things  │    │ • Validate      │    │ • Never break   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 2. Version Pinning Strategy

**Don't use `latest` tags in production!**

```json
// ❌ Bad - unpredictable
{
  "airbyte-src-image": "airbyte/source-stripe:latest",
  "airbyte-dst-image": "airbyte/destination-s3:latest"
}

// ✅ Good - predictable
{
  "airbyte-src-image": "airbyte/source-stripe:2.1.4",
  "airbyte-dst-image": "airbyte/destination-s3:0.4.2"
}
```

### 3. Automated Monitoring Setup

Create a monitoring system to track Airbyte releases:

#### Monitor Script

```bash
#!/bin/bash
# File: scripts/monitor-airbyte-releases.sh

# Configuration
CONNECTORS_FILE="config/connectors.txt"
WEBHOOK_URL="${SLACK_WEBHOOK_URL:-}"
LOG_FILE="logs/connector-updates.log"

# Function to get latest version
get_latest_version() {
    local connector="$1"
    docker pull "$connector:latest" &>/dev/null
    docker inspect "$connector:latest" --format='{{.Config.Labels.version}}' 2>/dev/null || echo "unknown"
}

# Function to get current version
get_current_version() {
    local connector="$1"
    if docker images --format "table {{.Repository}}:{{.Tag}}" | grep -q "$connector"; then
        docker images --format "table {{.Repository}}:{{.Tag}}" | grep "$connector" | head -1 | cut -d: -f2
    else
        echo "not-installed"
    fi
}

# Main monitoring function
check_connector_updates() {
    echo "$(date): Checking for connector updates..." >> "$LOG_FILE"
    
    while IFS= read -r connector; do
        [[ "$connector" =~ ^#.*$ ]] && continue  # Skip comments
        [[ -z "$connector" ]] && continue       # Skip empty lines
        
        current_version=$(get_current_version "$connector")
        latest_version=$(get_latest_version "$connector")
        
        if [[ "$current_version" != "$latest_version" && "$latest_version" != "unknown" ]]; then
            message="🔄 Update available for $connector: $current_version → $latest_version"
            echo "$message"
            echo "$(date): $message" >> "$LOG_FILE"
            
            # Send notification if webhook configured
            if [[ -n "$WEBHOOK_URL" ]]; then
                curl -X POST -H 'Content-type: application/json' \
                    --data "{\"text\":\"$message\"}" \
                    "$WEBHOOK_URL" &>/dev/null
            fi
        fi
    done < "$CONNECTORS_FILE"
}

# Create connectors file if it doesn't exist
if [[ ! -f "$CONNECTORS_FILE" ]]; then
    cat > "$CONNECTORS_FILE" << 'EOF'
# List your connectors here (one per line)
# Format: registry/name (without version tag)
airbyte/source-stripe
airbyte/source-postgres
airbyte/destination-s3
airbyte/destination-snowflake
EOF
    echo "Created $CONNECTORS_FILE - please edit it with your connectors"
fi

# Run the check
check_connector_updates
```

#### Automated Scheduling

```bash
# Add to crontab for daily checks
# Run: crontab -e
# Add line:
0 9 * * * /path/to/your/project/scripts/monitor-airbyte-releases.sh

# Or create a systemd timer (Linux)
# File: /etc/systemd/system/airbridge-monitor.timer
cat > /tmp/airbridge-monitor.timer << 'EOF'
[Unit]
Description=Monitor Airbyte connector updates
Requires=airbridge-monitor.service

[Timer]
OnCalendar=daily
Persistent=true

[Install]
WantedBy=timers.target
EOF

# File: /etc/systemd/system/airbridge-monitor.service
cat > /tmp/airbridge-monitor.service << 'EOF'
[Unit]
Description=Monitor Airbyte connector updates
After=network.target

[Service]
Type=oneshot
User=your-username
WorkingDirectory=/path/to/your/project
ExecStart=/path/to/your/project/scripts/monitor-airbyte-releases.sh
EOF
```

### 4. Testing Strategy

#### Automated Testing Pipeline

```python
# File: scripts/test-connector-updates.py
import os
import json
import subprocess
import sys
from pathlib import Path

class ConnectorTester:
    def __init__(self, config_dir="config", data_dir="data/test"):
        self.config_dir = Path(config_dir)
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def test_connector_version(self, connector_name, version, test_config):
        """Test a specific connector version"""
        print(f"🧪 Testing {connector_name}:{version}")
        
        # Create test configuration
        test_config_updated = test_config.copy()
        test_config_updated["airbyte-src-image"] = f"{connector_name}:{version}"
        
        # Write test config
        test_config_file = self.data_dir / f"test-{connector_name.replace('/', '-')}-{version}.json"
        with open(test_config_file, 'w') as f:
            json.dump(test_config_updated, f, indent=2)
        
        # Run test
        try:
            result = subprocess.run([
                'python', 'src/airbridge/run.py', 
                '-r', str(test_config_file)
            ], capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                print(f"✅ {connector_name}:{version} - SUCCESS")
                return True
            else:
                print(f"❌ {connector_name}:{version} - FAILED")
                print(f"Error: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print(f"⏰ {connector_name}:{version} - TIMEOUT")
            return False
        except Exception as e:
            print(f"💥 {connector_name}:{version} - EXCEPTION: {e}")
            return False
    
    def get_available_versions(self, connector_name, limit=5):
        """Get available versions for a connector"""
        try:
            # This is a simplified version - in reality you'd use Docker Registry API
            result = subprocess.run([
                'docker', 'search', '--limit', str(limit), connector_name
            ], capture_output=True, text=True)
            
            # For demo purposes, return some common version patterns
            return ['latest', '1.0.0', '1.1.0', '2.0.0']
        except:
            return ['latest']
    
    def run_compatibility_tests(self):
        """Run compatibility tests for all connectors"""
        print("🔍 Running connector compatibility tests...")
        
        # Load test configurations
        test_configs = {}
        test_config_dir = self.config_dir / "test"
        
        if test_config_dir.exists():
            for config_file in test_config_dir.glob("*.json"):
                with open(config_file) as f:
                    test_configs[config_file.stem] = json.load(f)
        
        results = {}
        
        for config_name, config in test_configs.items():
            connector_name = config.get("airbyte-src-image", "").split(":")[0]
            if not connector_name:
                continue
                
            print(f"\n📋 Testing configurations for {connector_name}")
            
            versions = self.get_available_versions(connector_name)
            results[connector_name] = {}
            
            for version in versions:
                success = self.test_connector_version(connector_name, version, config)
                results[connector_name][version] = success
        
        return results

if __name__ == "__main__":
    tester = ConnectorTester()
    results = tester.run_compatibility_tests()
    
    # Print summary
    print("\n" + "="*50)
    print("📊 COMPATIBILITY TEST SUMMARY")
    print("="*50)
    
    for connector, versions in results.items():
        print(f"\n{connector}:")
        for version, success in versions.items():
            status = "✅ PASS" if success else "❌ FAIL"
            print(f"  {version}: {status}")
```

### 5. Rollback Strategy

#### Version Management

```bash
#!/bin/bash
# File: scripts/manage-versions.sh

VERSIONS_FILE="config/connector-versions.json"

# Function to save current versions
save_current_versions() {
    echo "💾 Saving current connector versions..."
    
    {
        echo "{"
        echo "  \"timestamp\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\","
        echo "  \"connectors\": {"
        
        first=true
        docker images --format "table {{.Repository}}:{{.Tag}}" | grep airbyte | while read -r image; do
            if [[ "$first" == "true" ]]; then
                first=false
            else
                echo ","
            fi
            echo -n "    \"$image\": \"$(docker inspect "$image" --format='{{.Id}}')\""
        done
        
        echo ""
        echo "  }"
        echo "}"
    } > "$VERSIONS_FILE"
    
    echo "✅ Versions saved to $VERSIONS_FILE"
}

# Function to restore versions
restore_versions() {
    local backup_file="$1"
    
    if [[ ! -f "$backup_file" ]]; then
        echo "❌ Backup file not found: $backup_file"
        exit 1
    fi
    
    echo "🔄 Restoring connector versions from $backup_file..."
    
    # Parse JSON and restore images
    python3 << EOF
import json
import subprocess
import sys

try:
    with open('$backup_file') as f:
        data = json.load(f)
    
    for image, image_id in data['connectors'].items():
        print(f"Restoring {image}...")
        # In practice, you'd need to pull the specific version
        # This is a simplified example
        result = subprocess.run(['docker', 'pull', image], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Restored {image}")
        else:
            print(f"❌ Failed to restore {image}: {result.stderr}")
            
except Exception as e:
    print(f"❌ Error restoring versions: {e}")
    sys.exit(1)
EOF
}

# Function to create rollback point
create_rollback_point() {
    local name="$1"
    local backup_dir="backups/connector-versions"
    
    mkdir -p "$backup_dir"
    
    local backup_file="$backup_dir/rollback-$name-$(date +%Y%m%d-%H%M%S).json"
    
    save_current_versions
    cp "$VERSIONS_FILE" "$backup_file"
    
    echo "📦 Rollback point created: $backup_file"
    echo "To restore: $0 restore $backup_file"
}

# Main script logic
case "$1" in
    "save")
        save_current_versions
        ;;
    "restore")
        restore_versions "$2"
        ;;
    "rollback")
        create_rollback_point "$2"
        ;;
    *)
        echo "Usage: $0 {save|restore|rollback}"
        echo ""
        echo "Commands:"
        echo "  save                    - Save current connector versions"
        echo "  restore <backup-file>   - Restore from backup file"
        echo "  rollback <name>         - Create rollback point with name"
        echo ""
        echo "Examples:"
        echo "  $0 rollback before-update"
        echo "  $0 restore backups/connector-versions/rollback-before-update-20241201-143022.json"
        ;;
esac
```

### 6. Update Workflow

#### Safe Update Process

```bash
#!/bin/bash
# File: scripts/safe-update-workflow.sh

set -e  # Exit on any error

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

echo "🚀 Starting safe connector update workflow..."

# Step 1: Create rollback point
echo "📦 Step 1: Creating rollback point..."
./scripts/manage-versions.sh rollback "auto-$(date +%Y%m%d-%H%M%S)"

# Step 2: Pull latest versions to staging
echo "🔄 Step 2: Pulling latest connector versions..."
while IFS= read -r connector; do
    [[ "$connector" =~ ^#.*$ ]] && continue
    [[ -z "$connector" ]] && continue
    
    echo "Pulling $connector:latest..."
    docker pull "$connector:latest"
done < config/connectors.txt

# Step 3: Run compatibility tests
echo "🧪 Step 3: Running compatibility tests..."
python scripts/test-connector-updates.py

if [[ $? -ne 0 ]]; then
    echo "❌ Tests failed! Rolling back..."
    # Find latest rollback point
    latest_backup=$(ls -t backups/connector-versions/rollback-auto-*.json | head -1)
    ./scripts/manage-versions.sh restore "$latest_backup"
    exit 1
fi

# Step 4: Update production configurations
echo "📝 Step 4: Updating production configurations..."
python << 'EOF'
import json
import glob
import subprocess

def get_image_version(image_name):
    """Get the version tag of a Docker image"""
    try:
        result = subprocess.run(['docker', 'inspect', f'{image_name}:latest', 
                               '--format', '{{.Config.Labels.version}}'],
                               capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
        else:
            # Fallback to getting tag from image list
            result = subprocess.run(['docker', 'images', '--format', 
                                   'table {{.Repository}}:{{.Tag}}'],
                                   capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if image_name in line and ':latest' in line:
                    # Get the actual version tag if available
                    return 'latest'  # Simplified for demo
    except:
        pass
    return 'latest'

# Update all production config files
config_files = glob.glob('config/*.json')
for config_file in config_files:
    if 'test' in config_file or 'example' in config_file:
        continue
        
    print(f"Updating {config_file}...")
    
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    # Update source image version
    if 'airbyte-src-image' in config:
        image_name = config['airbyte-src-image'].split(':')[0]
        new_version = get_image_version(image_name)
        config['airbyte-src-image'] = f"{image_name}:{new_version}"
    
    # Update destination image version
    if 'airbyte-dst-image' in config:
        image_name = config['airbyte-dst-image'].split(':')[0]
        new_version = get_image_version(image_name)
        config['airbyte-dst-image'] = f"{image_name}:{new_version}"
    
    # Write back the updated config
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"✅ Updated {config_file}")
EOF

# Step 5: Test production configurations
echo "🔍 Step 5: Testing updated production configurations..."
for config_file in config/*.json; do
    [[ "$config_file" == *"test"* ]] && continue
    [[ "$config_file" == *"example"* ]] && continue
    
    echo "Testing $config_file..."
    timeout 60 python src/airbridge/run.py -r "$config_file" --dry-run || {
        echo "❌ Production test failed for $config_file"
        echo "Rolling back..."
        latest_backup=$(ls -t backups/connector-versions/rollback-auto-*.json | head -1)
        ./scripts/manage-versions.sh restore "$latest_backup"
        exit 1
    }
done

# Step 6: Clean up old images
echo "🧹 Step 6: Cleaning up old images..."
docker image prune -f

echo "✅ Safe update workflow completed successfully!"
echo "📊 Summary:"
echo "  - Rollback point created"
echo "  - Connectors updated"
echo "  - Tests passed"
echo "  - Production configs updated"
echo "  - Old images cleaned up"
```

### 7. Integration with CI/CD

#### GitHub Actions Example

```yaml
# File: .github/workflows/connector-updates.yml
name: Connector Updates

on:
  schedule:
    # Run weekly on Sundays at 2 AM UTC
    - cron: '0 2 * * 0'
  workflow_dispatch:  # Allow manual triggering

jobs:
  check-updates:
    runs-on: ubuntu-latest
    
    steps:
    - name: Checkout code
      uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v2
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install python-dotenv requests
    
    - name: Check for connector updates
      run: |
        chmod +x scripts/*.sh
        ./scripts/monitor-airbyte-releases.sh
    
    - name: Run compatibility tests
      run: |
        python scripts/test-connector-updates.py
    
    - name: Create pull request if updates available
      if: success()
      uses: peter-evans/create-pull-request@v5
      with:
        token: ${{ secrets.GITHUB_TOKEN }}
        commit-message: 'chore: update Airbyte connectors'
        title: 'Automated Connector Updates'
        body: |
          This PR contains automated updates to Airbyte connectors.
          
          ## Changes
          - Updated connector versions based on latest Airbyte releases
          - All compatibility tests passed
          
          ## Testing
          - [ ] Review updated connector versions
          - [ ] Test critical pipelines in staging
          - [ ] Deploy to production
        branch: automated-connector-updates
        delete-branch: true
```

## Best Practices Summary

### DO ✅
- **Pin specific versions** in production
- **Test updates** in isolated environments
- **Create rollback points** before updates
- **Monitor for breaking changes** in Airbyte releases
- **Automate the monitoring** process
- **Document your connector versions** and update history

### DON'T ❌  
- **Use `latest` tags** in production
- **Update all connectors** at once
- **Skip testing** updated connectors
- **Ignore breaking change** announcements
- **Update without** rollback strategy
- **Mix development and production** connector versions

## Next Steps

1. **[Set up monitoring](./02-monitoring-setup.md)** - Implement automated monitoring
2. **[Create test pipelines](./03-testing-pipelines.md)** - Build comprehensive test suites
3. **[Deploy safely](./04-deployment-strategies.md)** - Learn safe deployment practices

## Quick Reference Commands

```bash
# Monitor for updates
./scripts/monitor-airbyte-releases.sh

# Create rollback point
./scripts/manage-versions.sh rollback "before-major-update"

# Run safe update workflow
./scripts/safe-update-workflow.sh

# Test specific connector version
python scripts/test-connector-updates.py

# Restore from backup
./scripts/manage-versions.sh restore backups/rollback-point.json
``` 