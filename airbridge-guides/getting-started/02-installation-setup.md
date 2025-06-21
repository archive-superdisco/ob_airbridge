# Installation & Setup

## Prerequisites

Before setting up Airbridge, ensure you have:

- 🐍 **Python 3.8+** (Python 3.11 recommended)
- 🐳 **Docker** (for running Airbyte connectors)
- 💾 **Git** (for cloning repositories)
- 🔧 **pip** or **poetry** (for Python package management)

## Step 1: Verify Prerequisites

```bash
# Check Python version
python --version
# Should show Python 3.8.x or higher

# Check Docker
docker --version
# Should show Docker version info

# Test Docker is running
docker ps
# Should show running containers (or empty list if none running)
```

## Step 2: Clone and Set Up Airbridge

### Option A: From Your Repository

```bash
# Clone your repository
git clone https://github.com/superdisco-main/ob_airbridge.git
cd ob_airbridge

# Install dependencies
pip install -r requirements.txt

# Or if using poetry
poetry install
```

### Option B: From Original Repository

```bash
# Clone original repository
git clone https://github.com/airbytehq/airbridge.git
cd airbridge

# Install dependencies
pip install -r requirements.txt
```

## Step 3: Verify Installation

```bash
# Test basic functionality
cd src/airbridge
python run.py --help

# Should show Airbridge help text
```

## Step 4: Set Up Directory Structure

Create the recommended directory structure:

```bash
# Create directories for configurations
mkdir -p config/{sources,destinations,catalogs,test}
mkdir -p data/{input,output,temp}
mkdir -p logs
mkdir -p scripts

# Your structure should look like:
# .
# ├── config/
# │   ├── sources/
# │   ├── destinations/
# │   ├── catalogs/
# │   └── test/
# ├── data/
# │   ├── input/
# │   ├── output/
# │   └── temp/
# ├── logs/
# ├── scripts/
# └── src/airbridge/
```

## Step 5: Configure Environment

### Create Environment File

```bash
# Create .env file for sensitive data
cat > .env << 'EOF'
# Airbyte Configuration
AIRBYTE_VERSION=0.50.0

# Docker Configuration
DOCKER_REGISTRY=airbyte

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/airbridge.log

# Data Paths
DATA_DIR=./data
CONFIG_DIR=./config

# Optional: Notification Settings
SLACK_WEBHOOK_URL=your_webhook_url_here
EOF
```

### Load Environment Variables

```bash
# Option 1: Source the file
source .env

# Option 2: Use python-dotenv (recommended)
pip install python-dotenv
```

## Step 6: Test with a Simple Pipeline

### Download Test Connectors

```bash
# Pull some common connectors for testing
docker pull airbyte/source-file:latest
docker pull airbyte/destination-local-json:latest
```

### Create Test Configuration

```bash
# Create a simple file source config
cat > config/sources/test-file-source.json << 'EOF'
{
  "dataset_name": "test_data",
  "format": "csv",
  "url": "https://raw.githubusercontent.com/airbytehq/airbyte/master/airbyte-integrations/connectors/source-file/integration_tests/sample_files/csv/epidemiology.csv",
  "provider": {
    "storage": "HTTPS"
  }
}
EOF

# Create a local JSON destination config
cat > config/destinations/test-local-destination.json << 'EOF'
{
  "destination_path": "/local/data/output"
}
EOF

# Create a basic catalog
cat > config/catalogs/test-catalog.json << 'EOF'
{
  "streams": [
    {
      "stream": {
        "name": "epidemiology",
        "json_schema": {
          "type": "object",
          "properties": {
            "date": { "type": "string" },
            "country_code": { "type": "string" },
            "country_name": { "type": "string" },
            "new_cases": { "type": "integer" },
            "new_deaths": { "type": "integer" }
          }
        }
      },
      "sync_mode": "full_refresh",
      "destination_sync_mode": "overwrite"
    }
  ]
}
EOF
```

### Run Test Pipeline

```bash
# Create run configuration
cat > config/test-run.json << 'EOF'
{
  "airbyte-src-image": "airbyte/source-file:latest",
  "airbyte-dst-image": "airbyte/destination-local-json:latest",
  "src-config-loc": "./config/sources/test-file-source.json",
  "dst-config-loc": "./config/destinations/test-local-destination.json",
  "catalog-loc": "./config/catalogs/test-catalog.json",
  "output-path": "./data/output",
  "job": "test-pipeline"
}
EOF

# Run the test
cd src/airbridge
python run.py -r ../../config/test-run.json
```

### Verify Results

```bash
# Check if data was written
ls -la data/output/

# You should see JSON files with the downloaded data
```

## Step 7: Set Up Logging

### Configure Python Logging

```python
# Create scripts/setup_logging.py
import logging
import os
from datetime import datetime

def setup_logging(log_level='INFO', log_file=None):
    """Set up logging configuration"""
    
    # Create logs directory if it doesn't exist
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    # Configure logging format
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Set up handlers
    handlers = [logging.StreamHandler()]  # Console output
    
    if log_file:
        handlers.append(logging.FileHandler(log_file))  # File output
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=handlers
    )
    
    return logging.getLogger('airbridge')

if __name__ == "__main__":
    logger = setup_logging('INFO', 'logs/airbridge.log')
    logger.info("Logging setup complete")
```

## Step 8: Create Helper Scripts

### Connector Management Script

```bash
# Create scripts/manage-connectors.sh
#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

case "$1" in
    "list")
        echo "Available connectors:"
        docker images | grep airbyte
        ;;
    "pull")
        if [ -z "$2" ]; then
            echo "Usage: $0 pull <connector-name>"
            echo "Example: $0 pull airbyte/source-stripe:latest"
            exit 1
        fi
        docker pull "$2"
        ;;
    "clean")
        echo "Cleaning up unused connector images..."
        docker image prune -f
        ;;
    "update")
        echo "Updating all connectors..."
        docker images --format "table {{.Repository}}:{{.Tag}}" | \
        grep airbyte | \
        while read -r image; do
            echo "Updating $image..."
            docker pull "$image"
        done
        ;;
    *)
        echo "Usage: $0 {list|pull|clean|update}"
        echo ""
        echo "Commands:"
        echo "  list   - List all Airbyte connector images"
        echo "  pull   - Pull a specific connector"
        echo "  clean  - Remove unused images"
        echo "  update - Update all existing connectors"
        ;;
esac
```

### Pipeline Runner Script

```bash
# Create scripts/run-pipeline.sh
#!/bin/bash

CONFIG_FILE="$1"

if [ -z "$CONFIG_FILE" ]; then
    echo "Usage: $0 <config-file>"
    echo "Example: $0 config/my-pipeline.json"
    exit 1
fi

if [ ! -f "$CONFIG_FILE" ]; then
    echo "Error: Config file '$CONFIG_FILE' not found"
    exit 1
fi

echo "Running pipeline with config: $CONFIG_FILE"
echo "Starting at: $(date)"

cd src/airbridge
python run.py -r "../../$CONFIG_FILE"

echo "Completed at: $(date)"
```

## Step 9: Validate Setup

### Run Validation Script

```python
# Create scripts/validate-setup.py
import os
import sys
import subprocess
import json
from pathlib import Path

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print("✅ Python version OK:", sys.version.split()[0])
        return True
    else:
        print("❌ Python version too old:", sys.version.split()[0])
        print("   Required: Python 3.8+")
        return False

def check_docker():
    """Check Docker availability"""
    try:
        result = subprocess.run(['docker', '--version'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Docker OK:", result.stdout.strip())
            return True
        else:
            print("❌ Docker not available")
            return False
    except FileNotFoundError:
        print("❌ Docker not installed")
        return False

def check_directory_structure():
    """Check if required directories exist"""
    required_dirs = [
        'config', 'config/sources', 'config/destinations', 
        'config/catalogs', 'data', 'logs', 'scripts'
    ]
    
    all_good = True
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print(f"✅ Directory exists: {dir_path}")
        else:
            print(f"❌ Directory missing: {dir_path}")
            all_good = False
    
    return all_good

def check_airbridge_import():
    """Check if Airbridge can be imported"""
    try:
        sys.path.append('src')
        from airbridge import run
        print("✅ Airbridge import OK")
        return True
    except ImportError as e:
        print(f"❌ Airbridge import failed: {e}")
        return False

def main():
    """Run all validation checks"""
    print("🔍 Validating Airbridge setup...\n")
    
    checks = [
        ("Python Version", check_python_version),
        ("Docker", check_docker),
        ("Directory Structure", check_directory_structure),
        ("Airbridge Import", check_airbridge_import)
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\n📋 Checking {name}:")
        result = check_func()
        results.append(result)
    
    print("\n" + "="*50)
    if all(results):
        print("🎉 All checks passed! Airbridge setup is complete.")
        print("\nNext steps:")
        print("1. Read the guides in airbridge-guides/")
        print("2. Try running your first pipeline")
        print("3. Set up connector monitoring")
    else:
        print("⚠️  Some checks failed. Please fix the issues above.")
        print("   Check the installation guide for help.")

if __name__ == "__main__":
    main()
```

### Run the Validation

```bash
# Make scripts executable
chmod +x scripts/*.sh

# Run validation
python scripts/validate-setup.py
```

## Troubleshooting Common Issues

### Python Import Issues

```bash
# If you get import errors, ensure Python path is set
export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"

# Or add to your .bashrc/.zshrc
echo 'export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"' >> ~/.bashrc
```

### Docker Permission Issues

```bash
# On Linux, you might need to add your user to docker group
sudo usermod -aG docker $USER

# Then log out and back in, or run:
newgrp docker
```

### Missing Dependencies

```bash
# Install additional common dependencies
pip install python-dotenv requests pyyaml

# For development
pip install pytest black flake8
```

## Next Steps

Now that Airbridge is set up, you're ready to:

1. **[Run Your First Pipeline](./03-first-pipeline.md)** - Create and execute a simple data pipeline
2. **[Learn About Connectors](../connector-management/01-staying-updated.md)** - Understand connector management
3. **[Explore Examples](../examples/01-popular-integrations.md)** - See real-world use cases

## Quick Reference

### Essential Commands

```bash
# Run a pipeline
cd src/airbridge && python run.py -r ../../config/my-pipeline.json

# List available connectors
docker images | grep airbyte

# Pull a new connector
docker pull airbyte/source-stripe:latest

# Check logs
tail -f logs/airbridge.log

# Validate setup
python scripts/validate-setup.py
```

### Key File Locations

- **Configurations**: `config/`
- **Data**: `data/`
- **Logs**: `logs/`
- **Scripts**: `scripts/`
- **Airbridge Code**: `src/airbridge/` 