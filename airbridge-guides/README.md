# Airbridge Complete Guide

Welcome to the comprehensive Airbridge guide! This documentation will help you understand, implement, and maintain Airbridge workflows with up-to-date Airbyte connectors.

## 🎯 What You're Actually Working With

You have **two complementary data tools**:

1. **🔄 ob_airbridge** - Lightweight data integration using Airbyte connectors
   - Syncs data between databases, APIs, and data warehouses
   - Uses Airbyte's proven connectors without the heavy platform
   - Perfect for ETL pipelines and real-time data sync

2. **📦 ob_bulkstash** - Bulk file transfer and storage management  
   - Uses `rclone` to sync files between cloud storage services
   - Handles large file transfers (S3 ↔ Google Cloud, SFTP, etc.)
   - Perfect for data lake operations and backup workflows

## 💡 Why Use Both Together?

**Perfect Data Pipeline Combo:**
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Sources  │    │   ob_airbridge  │    │  Data Warehouse │
│   (APIs, DBs)   │───▶│  (structured)   │───▶│   (Snowflake)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                ▲
                                │
┌─────────────────┐    ┌─────────────────┐
│   File Storage  │    │  ob_bulkstash   │
│   (S3, GCS)     │◀──▶│  (bulk files)   │
└─────────────────┘    └─────────────────┘
```

**Example Use Case:**
1. **ob_airbridge** syncs Stripe transaction data to Snowflake
2. **ob_bulkstash** moves CSV exports from S3 to Google Cloud for ML processing
3. Both work together for complete data operations

## 📚 Guide Structure

### 🚀 [Getting Started](./getting-started/)
- **[What is Airbridge?](./getting-started/01-what-is-airbridge.md)** - Understanding the difference between Airbyte and Airbridge
- **[Installation & Setup](./getting-started/02-installation-setup.md)** - Complete setup guide
- **[Your First Pipeline](./getting-started/03-first-pipeline.md)** - Running your first data pipeline

### 🔧 [Connector Management](./connector-management/)
- **[Staying Updated](./connector-management/01-staying-updated.md)** - How to keep connectors current with Airbyte releases
- **[Connector Discovery](./connector-management/02-connector-discovery.md)** - Finding and testing new connectors
- **[Custom Connectors](./connector-management/03-custom-connectors.md)** - Building your own connectors

### 🔄 [Workflows](./workflows/)
- **[Sync Strategy](./workflows/01-sync-strategy.md)** - Keeping Airbridge updated with Airbyte changes
- **[Monitoring Setup](./workflows/02-monitoring-setup.md)** - Pipeline monitoring and alerting
- **[Bulkstash Integration](./workflows/03-bulkstash-integration.md)** - Using both tools together

### 📋 [Examples](./examples/)
- **[Popular Integrations](./examples/01-popular-integrations.md)** - Common use cases and configurations
- **[Advanced Workflows](./examples/02-advanced-workflows.md)** - Complex multi-step pipelines
- **[File + Data Pipelines](./examples/03-file-data-pipelines.md)** - Combining Airbridge + Bulkstash

### 🐛 [Troubleshooting](./troubleshooting/)
- **[Common Issues](./troubleshooting/01-common-issues.md)** - Quick fixes for frequent problems
- **[Performance Tuning](./troubleshooting/02-performance-tuning.md)** - Optimizing pipeline performance
- **[Debugging Guide](./troubleshooting/03-debugging-guide.md)** - Step-by-step debugging process

## 🚀 Quick Start

### For Airbridge (Data Integration)
```bash
# Clone and setup
git clone https://github.com/superdisco-main/ob_airbridge.git
cd ob_airbridge

# Install dependencies
pip install -r requirements.txt

# Run your first sync
python start.py --source postgres --destination s3
```

### For Bulkstash (File Transfer)
```bash
# Clone and setup
git clone https://github.com/superdisco-main/ob_bulkstash.git
cd ob_bulkstash

# Pull Docker image
docker pull openbridge/ob_bulkstash

# Run file sync
docker run --env-file env/example.env openbridge/ob_bulkstash \
  rclone copy MYS3:source-bucket/ MYGS:destination-bucket/
```

## 🔗 Repository Links

- **ob_airbridge**: https://github.com/superdisco-main/ob_airbridge
- **ob_bulkstash**: https://github.com/superdisco-main/ob_bulkstash

## 📖 Next Steps

1. **New to data pipelines?** Start with [What is Airbridge?](./getting-started/01-what-is-airbridge.md)
2. **Ready to build?** Jump to [Installation & Setup](./getting-started/02-installation-setup.md)  
3. **Need specific examples?** Check out [Popular Integrations](./examples/01-popular-integrations.md)
4. **Having issues?** Visit [Common Issues](./troubleshooting/01-common-issues.md)

---

**💡 Pro Tip**: Airbridge handles your structured data (databases, APIs), while Bulkstash handles your files (CSV, logs, backups). Use them together for complete data operations!

## 🔄 Keeping Up with Airbyte Updates

One of the biggest challenges with Airbridge is staying current with Airbyte's rapidly evolving ecosystem. Our [Connector Management](./connector-management/) section provides:

- **Automated update strategies**
- **Version compatibility matrices**
- **Breaking change notifications**
- **Migration guides**

## 🆘 Need Help?

- Check our [Troubleshooting](./troubleshooting/) section
- Review [Common Issues](./troubleshooting/01-common-issues.md)
- Look at [Real-world Examples](./examples/02-real-world-cases.md)

## 📝 Contributing

This guide is designed to be comprehensive and up-to-date. If you find gaps or outdated information, please contribute improvements! 