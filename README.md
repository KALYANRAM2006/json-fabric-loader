# JSON Fabric Loader

Universal JSON data loader for Microsoft Fabric Lakehouse with configuration-driven approach.

## Overview

The JSON Fabric Loader is a powerful tool for loading JSON data into Microsoft Fabric Lakehouse Delta tables using a declarative, config-driven approach. It eliminates the need for writing custom ETL code by using configuration tables to define data mappings.

## Key Features

- **Configuration-Driven**: Define data mappings in config tables, not code
- **Unlimited Array Nesting**: Support for deeply nested JSON structures (4+ levels)
- **Interactive UI**: Web-based interface for creating configurations
- **Execution Logging**: Comprehensive tracking of all processing runs
- **Error Resilience**: Continues processing when individual configs fail
- **Spark SQL Compatible**: Works with Fabric Lakehouse Delta tables
- **Genesys ETL Migration**: Includes complete migration from Python ETL (13 tables)

## Quick Start

### 1. Create Config Tables

Run in Fabric Lakehouse Notebook:
```sql
-- Create configuration tables
sql/create_config_tables.sql
sql/create_loader_execution_log_table_spark.sql
```

### 2. Configure Data Source

Use the web UI or SQL to create configurations:
```sql
-- Example: Insert configuration
INSERT INTO Config.json_loader_configs ...
```

### 3. Run Universal Loader Notebook

Execute the V3 notebook:
```python
# Parameters
load_all = True
dry_run = False
```

## Architecture

```
json-fabric-loader/
├── backend/                # Python Flask API
│   └── app/
│       ├── routes.py      # API endpoints
│       └── services/      # Business logic
├── frontend/              # React UI
│   └── src/
│       ├── components/    # UI components
│       └── services/      # API client
├── sql/                   # SQL configurations
├── universal-json-loader/ # Fabric notebooks
└── docs/                  # Documentation
```

## Documentation

- [Quick Start Guide](QUICK_START_IK_GENESYS.md)
- [Warehouse Config Setup](WAREHOUSE_CONFIG_SETUP.md)
- [Genesys ETL Migration](GENESYS_ETL_MIGRATION_GUIDE.md)
- [Execution Logging](universal-json-loader/EXECUTION_LOGGING_SETUP_GUIDE.md)
- [Error Handling](universal-json-loader/ERROR_HANDLING_UPGRADE_GUIDE.md)

## Use Cases

### Genesys Call Center Data
Complete migration from 500+ line Python ETL to config-driven approach:
- 13 tables configured
- Auto-generated config IDs
- 95%+ code reduction

### General JSON Data
- API responses
- IoT sensor data
- Log files
- Any nested JSON structure

## Requirements

- Microsoft Fabric Lakehouse
- Python 3.8+
- Node.js 16+ (for UI)
- Spark 3.4+

## Installation

### Backend
```bash
cd backend
pip install -r requirements.txt
python app.py
```

### Frontend
```bash
cd frontend
npm install
npm start
```

## Contributing

This is an internal Cedars-Sinai project. For questions or issues, contact the Data Engineering team.

## License

Internal use only - Cedars-Sinai Health System

## Authors

- Data Engineering Team, Cedars-Sinai Health System
- Built with assistance from Claude AI (Anthropic)
