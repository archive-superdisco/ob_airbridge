# What is Airbridge?

## The Confusion: Airbyte vs Airbridge

If you're here, you're probably confused about the difference between **Airbyte** and **Airbridge**. You're not alone! Let's clear this up.

## Airbyte: The Full Platform

**Airbyte** is a complete data integration platform that includes:

- 🖥️ **Web UI Dashboard** - Visual interface for managing pipelines
- 🗄️ **Database** - PostgreSQL for storing configurations and metadata
- 🔄 **Orchestration Engine** - Scheduling and workflow management
- 📊 **Monitoring & Logging** - Real-time pipeline monitoring
- 👥 **Multi-user Support** - Team collaboration features
- 🐳 **Multiple Services** - Web server, database, workers, scheduler

### What Airbyte Looks Like

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web UI        │    │   Database      │    │   Scheduler     │
│   (Port 8000)   │    │   (PostgreSQL)  │    │   (Temporal)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                        │                        │
         └────────────────────────┼────────────────────────┘
                                  │
                    ┌─────────────────┐
                    │   Docker        │
                    │   Connectors    │
                    └─────────────────┘
```

## Airbridge: The Lightweight Alternative

**Airbridge** is a minimal Python wrapper that:

- 🐍 **Python Script Only** - No web interface, no database
- 🐳 **Uses Airbyte Connectors** - Same Docker images, same reliability
- ⚡ **Minimal Resources** - Uses 90% fewer resources than full Airbyte
- 📝 **Command Line** - Controlled via CLI commands
- 🔧 **Simple Configuration** - JSON config files

### What Airbridge Looks Like

```
┌─────────────────┐
│   Python Script │ ──────► Docker Connector ──────► Your Data
│   (Airbridge)   │
└─────────────────┘
```

## When to Use Each

### Choose Airbyte When:
- ✅ You need a web interface for non-technical users
- ✅ You want visual pipeline management
- ✅ You need team collaboration features
- ✅ You want built-in scheduling and monitoring
- ✅ You have dedicated infrastructure resources

### Choose Airbridge When:
- ✅ You prefer command-line tools
- ✅ You want minimal resource usage
- ✅ You're building automated workflows
- ✅ You need simple, reliable data pipelines
- ✅ You want to integrate with your own scheduling system

## Real-World Analogy

Think of it like transportation:

- **Airbyte** = Taking a fully-equipped tour bus
  - Comfortable, has amenities, guided experience
  - But requires more fuel, maintenance, and planning

- **Airbridge** = Taking your own car
  - Direct, efficient, you control the route
  - Minimal overhead, but you handle the navigation

## The Bottom Line

**Airbridge doesn't replace Airbyte's web interface because it's not supposed to have one.** 

It's designed for developers who want the power of Airbyte connectors without the complexity of the full platform.

## Next Steps

Now that you understand what Airbridge is, let's get it set up:
- [Installation & Setup](./02-installation-setup.md)
- [Your First Pipeline](./03-first-pipeline.md) 