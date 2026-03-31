# Lakehouse Table-Based Config Guide

## Overview

This guide explains how to use **Lakehouse tables** to store Universal JSON Loader configurations instead of JSON files.

---

## ✅ Key Features

1. **Spark SQL Compatible** - All SQL generated uses Spark SQL syntax
2. **Auto-Generated IDs** - Config IDs and Mapping IDs are automatically unique
3. **Lakehouse-Based** - Config tables stored in Fabric Lakehouse (not Warehouse)
4. **Easy Management** - Query and manage configs via SQL in notebooks

---

## 📋 Table Schema

### Table 1: `config.json_loader_configs`
```sql
CREATE TABLE config.json_loader_configs (
    config_id INT,
    config_name VARCHAR(255),
    enabled INT,
    source_type VARCHAR(50),
    source_path VARCHAR(500),
    source_multiline INT,
    source_is_array INT,
    target_schema VARCHAR(100),
    target_table VARCHAR(255),
    load_mode VARCHAR(50),
    merge_keys VARCHAR(500),
    where_clause VARCHAR(1000),
    custom_transforms VARCHAR(2000),
    schedule_frequency VARCHAR(50),
    created_date VARCHAR(50),
    modified_date VARCHAR(50),
    created_by VARCHAR(100),
    last_run_date VARCHAR(50),
    last_run_status VARCHAR(50),
    last_run_message VARCHAR(2000),
    last_row_count BIGINT
);
```

### Table 2: `config.json_loader_column_mappings`
```sql
CREATE TABLE config.json_loader_column_mappings (
    mapping_id INT,
    config_id INT,
    column_name VARCHAR(255),
    json_path VARCHAR(500),
    data_type VARCHAR(50),
    ordinal_position INT,
    created_date VARCHAR(50)
);
```

---

## 🚀 How to Use

### Step 1: Create Config Tables in Lakehouse

Run this SQL in a Lakehouse notebook to create the tables:

```sql
-- Run: sql/create_config_tables.sql
CREATE SCHEMA IF NOT EXISTS config;

-- Then create both tables (see create_config_tables.sql for full schema)
```

### Step 2: Generate Configuration via Web UI

1. Open http://localhost:5173
2. Upload JSON and configure columns
3. Click **"Warehouse Tables (V3)"** option
4. Click **"Generate Spark SQL"**
5. Copy the generated SQL

### Step 3: Insert Config into Lakehouse

Run the generated SQL in your Lakehouse notebook:

```sql
-- Example: Generated Spark SQL
INSERT INTO config.json_loader_configs (
    config_id, config_name, enabled,
    source_type, source_path, source_multiline, source_is_array,
    target_schema, target_table,
    load_mode, merge_keys, where_clause, custom_transforms,
    schedule_frequency, created_date, modified_date, created_by
)
VALUES (
    (SELECT COALESCE(MAX(config_id), 0) + 1 FROM config.json_loader_configs),
    'MY_CONFIG',
    1,
    'lakehouse',
    'Files/data/*.json',
    1, 0,
    'dbo', 'my_table',
    'append', NULL, NULL, NULL,
    'manual',
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    'WebUI'
);

-- Column mappings follow...
```

### Step 4: Run V3 Notebook

Use the `Universal_JSON_Loader_V3` notebook with your configs:

```python
# Cell 2: Parameters
config_name = "MY_CONFIG"  # Or set load_all = True
load_all = False
dry_run = False
```

---

## 🔑 Key Differences from V2 (JSON Files)

| Feature | V2 (JSON Files) | V3 (Lakehouse Tables) |
|---------|----------------|----------------------|
| **Config Storage** | `Files/configs/loader_configs.json` | `config.json_loader_configs` table |
| **Deployment** | Upload JSON file to Lakehouse | Run Spark SQL INSERT |
| **Management** | Edit JSON file | Run SQL queries |
| **Tracking** | No built-in tracking | Last run status/timestamp in table |
| **Querying** | Parse JSON | Simple SQL SELECT |
| **Version Control** | Git-friendly (JSON) | Table-based (query history) |

---

## 🆔 Unique ID Management

### Config IDs
- **Auto-generated** using: `(SELECT COALESCE(MAX(config_id), 0) + 1 FROM config.json_loader_configs)`
- **Guarantees uniqueness** - Each config gets the next available ID
- **No manual assignment needed**

### Mapping IDs
- **Auto-generated** per column mapping
- **Sequential** within each config
- **Formula**: `(SELECT COALESCE(MAX(mapping_id), 0) FROM config.json_loader_column_mappings) + {ordinal}`

---

## 📝 Pre-Built Config Scripts

We've created SQL INSERT scripts for 5 Genesys configs:

1. **`insert_genesys_conversations_config.sql`** - 8 columns
2. **`insert_genesys_queue_config.sql`** - 3 columns
3. **`insert_genesys_skills_config.sql`** - 5 columns
4. **`insert_genesys_users_config.sql`** - 7 columns
5. **`create_config_tables.sql`** (lines 81-143) - GENESYS_CONVERSATIONS_PARTICIPANTS (20 columns)

---

## 🔍 Querying Configurations

### List All Configs
```sql
SELECT
    config_id,
    config_name,
    enabled,
    target_schema,
    target_table,
    last_run_status,
    last_run_date
FROM config.json_loader_configs
ORDER BY config_name;
```

### Get Config with Columns
```sql
SELECT
    c.config_name,
    cm.column_name,
    cm.json_path,
    cm.data_type
FROM config.json_loader_configs c
LEFT JOIN config.json_loader_column_mappings cm
    ON c.config_id = cm.config_id
WHERE c.config_name = 'MY_CONFIG'
ORDER BY cm.ordinal_position;
```

### Check for Duplicates Before Insert
```sql
SELECT COUNT(*) as exists_count
FROM config.json_loader_configs
WHERE config_name = 'MY_CONFIG';
-- If exists_count > 0, config already exists
```

---

## ⚠️ Important Notes

1. **Lakehouse, Not Warehouse**: Config tables are stored in **Lakehouse** (not Warehouse) because:
   - Spark SQL is used in notebooks
   - No ODBC connection needed
   - Better performance for PySpark operations

2. **Unique Config Names**: Each `config_name` should be unique
   - Check before inserting: `SELECT COUNT(*) FROM config.json_loader_configs WHERE config_name = 'NAME'`

3. **ID Auto-Generation**: Never manually set config_id or mapping_id
   - Let the SQL subqueries handle ID generation
   - This ensures uniqueness

4. **Spark SQL Syntax**: All SQL uses Spark syntax:
   - `COALESCE()` instead of `ISNULL()`
   - `date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')` instead of `GETDATE()`

---

## 🎯 Quick Start Checklist

- [ ] Create `config` schema in Lakehouse
- [ ] Run `create_config_tables.sql` to create tables
- [ ] Generate config via web UI or use pre-built SQL scripts
- [ ] Insert configs using generated Spark SQL
- [ ] Verify: `SELECT * FROM config.json_loader_configs;`
- [ ] Create V3 notebook with 7 cells (see earlier instructions)
- [ ] Run notebook with `config_name` parameter
- [ ] Optionally set `load_all = True` to process all configs

---

## 📞 Support

For issues or questions:
- Check the generated SQL for syntax errors
- Verify tables exist: `SHOW TABLES IN config;`
- Check config exists: `SELECT * FROM config.json_loader_configs WHERE config_name = 'NAME';`
- Review notebook output for error messages

---

**Last Updated**: 2026-03-26
**Version**: 3.0 (Lakehouse Table-Based)
