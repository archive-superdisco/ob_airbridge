# Staying Updated with Airbyte Connectors

## The Challenge

**Airbyte releases new connector versions frequently** - sometimes weekly! Each update can include:
- 🆕 New features and capabilities
- 🐛 Bug fixes and performance improvements
- 💥 Breaking changes to configurations
- 🔒 Security patches

**The problem**: Airbridge uses these connectors directly, so you need a strategy to stay current without breaking your pipelines.

## Update Strategy Framework

### 1. Monitor Airbyte Releases

#### Automated Monitoring Setup

Create a monitoring script to track connector updates:

```bash
#!/bin/bash
# save as: scripts/monitor-connectors.sh

# List of connectors you use
CONNECTORS=(
    "airbyte/source-stripe"
    "airbyte/destination-s3"
    "airbyte/source-postgres"
    "airbyte/destination-bigquery"
)

echo "Checking for connector updates..."
for connector in "${CONNECTORS[@]}"; do
    echo "Checking $connector..."
    
    # Get latest tag from Docker Hub
    latest=$(curl -s "https://registry.hub.docker.com/v2/repositories/$connector/tags/" | \
             jq -r '.results[0].name' 2>/dev/null)
    
    # Get current local version
    current=$(docker images --format "table {{.Repository}}:{{.Tag}}" | \
              grep "$connector" | head -1 | cut -d: -f2)
    
    echo "  Current: $current"
    echo "  Latest:  $latest"
    
    if [ "$current" != "$latest" ]; then
        echo "  ⚠️  UPDATE AVAILABLE!"
    else
        echo "  ✅ Up to date"
    fi
    echo ""
done
```

#### GitHub Release Monitoring

Set up GitHub notifications for Airbyte releases:

1. Go to https://github.com/airbytehq/airbyte
2. Click "Watch" → "Custom" → "Releases"
3. Enable email notifications

### 2. Version Management Strategy

#### Use Specific Versions (Recommended)

Instead of using `latest`, pin to specific versions:

```json
{
    "airbyte-src-image": "airbyte/source-stripe:0.4.5",
    "airbyte-dst-image": "airbyte/destination-s3:0.3.2"
}
```

#### Create Version Lock File

Track all your connector versions:

```json
// connector-versions.json
{
    "last_updated": "2024-01-15",
    "connectors": {
        "airbyte/source-stripe": {
            "current": "0.4.5",
            "tested": "0.4.5",
            "latest_available": "0.4.7",
            "notes": "0.4.6 had breaking changes in webhook config"
        },
        "airbyte/destination-s3": {
            "current": "0.3.2",
            "tested": "0.3.2", 
            "latest_available": "0.3.3",
            "notes": "Minor bug fixes, safe to upgrade"
        }
    }
}
```

### 3. Safe Update Process

#### Step 1: Test Environment Setup

Create a testing pipeline configuration:

```json
// config/test-pipeline.json
{
    "airbyte-src-image": "airbyte/source-stripe:NEW_VERSION",
    "airbyte-dst-image": "airbyte/destination-s3:CURRENT_VERSION",
    "src-config-loc": "./config/test/stripe-config.json",
    "dst-config-loc": "./config/test/s3-config.json",
    "catalog-loc": "./config/test/catalog.json",
    "output-path": "./tmp/test-output",
    "job": "test-update"
}
```

#### Step 2: Automated Testing Script

```bash
#!/bin/bash
# save as: scripts/test-connector-update.sh

CONNECTOR=$1
NEW_VERSION=$2

if [ -z "$CONNECTOR" ] || [ -z "$NEW_VERSION" ]; then
    echo "Usage: $0 <connector> <new_version>"
    echo "Example: $0 airbyte/source-stripe 0.4.6"
    exit 1
fi

echo "Testing $CONNECTOR:$NEW_VERSION..."

# Pull new version
docker pull "$CONNECTOR:$NEW_VERSION"

# Run test pipeline
python -c "
import sys
sys.path.append('src')
from airbridge.run import main
import json

# Load test config
with open('config/test-pipeline.json') as f:
    config = json.load(f)

# Update connector version
if 'source' in '$CONNECTOR':
    config['airbyte-src-image'] = '$CONNECTOR:$NEW_VERSION'
else:
    config['airbyte-dst-image'] = '$CONNECTOR:$NEW_VERSION'

# Save updated config
with open('config/test-pipeline-updated.json', 'w') as f:
    json.dump(config, f, indent=2)

print('Test configuration updated')
"

# Run the test
echo "Running test pipeline..."
cd src/airbridge && python run.py -r ../../config/test-pipeline-updated.json

if [ $? -eq 0 ]; then
    echo "✅ Test passed! Safe to upgrade."
else
    echo "❌ Test failed! Check logs before upgrading."
    exit 1
fi
```

### 4. Breaking Change Management

#### Common Breaking Changes

1. **Configuration Schema Changes**
   - New required fields
   - Renamed fields
   - Removed fields

2. **Catalog Schema Changes**
   - Stream name changes
   - Field type changes
   - New required streams

3. **Authentication Changes**
   - New OAuth scopes
   - API version updates
   - Credential format changes

#### Migration Script Template

```python
# scripts/migrate-config.py
import json
import sys
from typing import Dict, Any

def migrate_stripe_config_v4_5_to_v4_6(config: Dict[str, Any]) -> Dict[str, Any]:
    """Migrate Stripe config from v4.5 to v4.6"""
    
    # Example: webhook_secret is now required
    if 'webhook_secret' not in config:
        print("⚠️  WARNING: webhook_secret is now required in v4.6")
        config['webhook_secret'] = input("Enter webhook secret: ")
    
    # Example: start_date format changed
    if 'start_date' in config:
        # Convert from YYYY-MM-DD to ISO format
        if 'T' not in config['start_date']:
            config['start_date'] = config['start_date'] + 'T00:00:00Z'
    
    return config

def migrate_config(connector: str, old_version: str, new_version: str, config_path: str):
    """Generic config migration function"""
    
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Apply specific migrations
    if connector == 'airbyte/source-stripe':
        if old_version == '0.4.5' and new_version == '0.4.6':
            config = migrate_stripe_config_v4_5_to_v4_6(config)
    
    # Backup original
    backup_path = f"{config_path}.backup-{old_version}"
    with open(backup_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    # Save migrated config
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"✅ Config migrated from {old_version} to {new_version}")
    print(f"📁 Backup saved to {backup_path}")

if __name__ == "__main__":
    if len(sys.argv) != 5:
        print("Usage: python migrate-config.py <connector> <old_version> <new_version> <config_path>")
        sys.exit(1)
    
    migrate_config(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
```

### 5. Automated Update Workflow

#### Complete Update Script

```bash
#!/bin/bash
# save as: scripts/update-connector.sh

set -e  # Exit on any error

CONNECTOR=$1
NEW_VERSION=$2
CONFIG_PATH=$3

if [ -z "$CONNECTOR" ] || [ -z "$NEW_VERSION" ] || [ -z "$CONFIG_PATH" ]; then
    echo "Usage: $0 <connector> <new_version> <config_path>"
    exit 1
fi

echo "🔄 Starting connector update process..."

# Step 1: Get current version
CURRENT_VERSION=$(docker images --format "table {{.Repository}}:{{.Tag}}" | \
                  grep "$CONNECTOR" | head -1 | cut -d: -f2)

echo "📋 Current version: $CURRENT_VERSION"
echo "📋 Target version:  $NEW_VERSION"

# Step 2: Pull new version
echo "📥 Pulling new connector version..."
docker pull "$CONNECTOR:$NEW_VERSION"

# Step 3: Run migration if needed
echo "🔧 Checking for config migrations..."
python scripts/migrate-config.py "$CONNECTOR" "$CURRENT_VERSION" "$NEW_VERSION" "$CONFIG_PATH"

# Step 4: Test the update
echo "🧪 Testing new connector version..."
bash scripts/test-connector-update.sh "$CONNECTOR" "$NEW_VERSION"

# Step 5: Update version lock file
echo "📝 Updating version lock file..."
python -c "
import json
from datetime import datetime

with open('connector-versions.json', 'r') as f:
    versions = json.load(f)

versions['last_updated'] = datetime.now().strftime('%Y-%m-%d')
versions['connectors']['$CONNECTOR']['current'] = '$NEW_VERSION'
versions['connectors']['$CONNECTOR']['tested'] = '$NEW_VERSION'

with open('connector-versions.json', 'w') as f:
    json.dump(versions, f, indent=2)
"

echo "✅ Connector update completed successfully!"
echo "📋 Summary:"
echo "   Connector: $CONNECTOR"
echo "   From:      $CURRENT_VERSION"
echo "   To:        $NEW_VERSION"
echo "   Config:    $CONFIG_PATH"
```

### 6. Monitoring and Alerts

#### Set Up Slack/Discord Notifications

```python
# scripts/notify-updates.py
import requests
import json

def send_slack_notification(webhook_url: str, message: str):
    """Send notification to Slack"""
    payload = {
        "text": message,
        "username": "Airbridge Monitor",
        "icon_emoji": ":airplane:"
    }
    
    response = requests.post(webhook_url, json=payload)
    return response.status_code == 200

def check_and_notify():
    """Check for updates and notify if found"""
    
    # Your connector checking logic here
    updates_available = [
        {"connector": "airbyte/source-stripe", "current": "0.4.5", "latest": "0.4.7"},
        {"connector": "airbyte/destination-s3", "current": "0.3.2", "latest": "0.3.3"}
    ]
    
    if updates_available:
        message = "🔄 Connector updates available:\n"
        for update in updates_available:
            message += f"• {update['connector']}: {update['current']} → {update['latest']}\n"
        
        # Replace with your webhook URL
        webhook_url = "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
        send_slack_notification(webhook_url, message)

if __name__ == "__main__":
    check_and_notify()
```

## Best Practices Summary

1. **📌 Pin Versions**: Never use `latest` in production
2. **🧪 Test First**: Always test updates in a separate environment
3. **📋 Track Changes**: Maintain a version lock file
4. **🔄 Automate**: Use scripts for consistent update processes
5. **📢 Monitor**: Set up notifications for new releases
6. **💾 Backup**: Always backup configs before migrations
7. **📚 Document**: Keep notes about breaking changes and workarounds

## Next Steps

- [Connector Discovery](./02-connector-discovery.md) - Finding new connectors
- [Version Management](./03-version-management.md) - Advanced version strategies 