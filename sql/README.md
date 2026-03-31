# Warehouse-Based Configuration System

This approach stores JSON loader configurations in Fabric Warehouse tables instead of JSON files, providing better manageability, queryability, and audit trails.

## Benefits

✅ **Centralized Management**: All configs in one place, queryable via SQL
✅ **Version Control**: Track changes with modified_date and modified_by
✅ **Execution Tracking**: Automatically log run status, timestamps, and row counts
✅ **Easy Updates**: Modify configs using simple SQL UPDATE statements
✅ **Better Security**: Control access via warehouse permissions
✅ **Audit Trail**: See who created/modified configs and when

## Setup Instructions

### 1. Create Config Tables

Run the SQL script in your Fabric Warehouse:

```sql
-- Open in Fabric Warehouse Query Editor
-- File: sql/create_config_tables.sql
```

This creates two tables:
- `config.json_loader_configs` - Main configuration table
- `config.json_loader_column_mappings` - Column mapping details

### 2. Add Your Configurations

Insert your config data using SQL:

```sql
-- Insert main config
INSERT INTO config.json_loader_configs (
    config_name,
    enabled,
    source_path,
    target_table,
    load_mode,
    created_by
)
VALUES (
    'MY_CONFIG_NAME',
    1,  -- enabled
    'Files/my-data/*.json',
    'MY_TARGET_TABLE',
    'append',
    'YourName'
);

-- Get the config_id
DECLARE @config_id INT = SCOPE_IDENTITY();

-- Insert column mappings
INSERT INTO config.json_loader_column_mappings (config_id, column_name, json_path, data_type, ordinal_position)
VALUES
    (@config_id, 'id', '$.id', 'STRING', 1),
    (@config_id, 'name', '$.name', 'STRING', 2),
    (@config_id, 'email', '$.email', 'STRING', 3);
```

### 3. Use the Notebook

Open the new notebook: `Universal_JSON_Loader_V3_Warehouse_Config.ipynb`

1. **Attach Both Connections**:
   - Lakehouse: For reading JSON data files
   - Warehouse: For reading config tables

2. **Set Parameters** (Cell 1):
   ```python
   config_name = "MY_CONFIG_NAME"  # Name of config to run
   load_all = False                 # Set True to run all enabled configs
   warehouse_name = "your_warehouse"  # Your warehouse name
   ```

3. **Run the Notebook**: Execute all cells

## Managing Configurations

### View All Configs

```sql
SELECT
    config_name,
    enabled,
    source_path,
    target_table,
    load_mode,
    last_run_date,
    last_run_status,
    last_row_count
FROM config.json_loader_configs
ORDER BY config_name;
```

### Enable/Disable a Config

```sql
UPDATE config.json_loader_configs
SET enabled = 0  -- Disable
WHERE config_name = 'MY_CONFIG_NAME';
```

### Add a New Column Mapping

```sql
INSERT INTO config.json_loader_column_mappings (
    config_id,
    column_name,
    json_path,
    data_type,
    ordinal_position
)
SELECT
    config_id,
    'new_column_name',
    '$.path.to.field',
    'STRING',
    (SELECT MAX(ordinal_position) + 1 FROM config.json_loader_column_mappings WHERE config_id = c.config_id)
FROM config.json_loader_configs c
WHERE c.config_name = 'MY_CONFIG_NAME';
```

### Update Source Path

```sql
UPDATE config.json_loader_configs
SET source_path = 'Files/new-path/*.json',
    modified_date = GETDATE(),
    modified_by = 'YourName'
WHERE config_name = 'MY_CONFIG_NAME';
```

### Check Execution History

```sql
SELECT
    config_name,
    last_run_date,
    last_run_status,
    last_row_count,
    last_run_message
FROM config.json_loader_configs
WHERE last_run_date >= DATEADD(day, -7, GETDATE())
ORDER BY last_run_date DESC;
```

## Table Schema

### config.json_loader_configs

| Column | Type | Description |
|--------|------|-------------|
| config_id | INT | Primary key (identity) |
| config_name | NVARCHAR(255) | Unique config name |
| enabled | BIT | Enable/disable config |
| source_path | NVARCHAR(1000) | Path to JSON files |
| source_multiline | BIT | JSON multiline mode |
| source_is_array | BIT | Root-level array handling |
| target_schema | NVARCHAR(128) | Target schema (default: dbo) |
| target_table | NVARCHAR(128) | Target table name |
| load_mode | NVARCHAR(50) | append, overwrite, merge |
| merge_keys | NVARCHAR(500) | Comma-separated merge keys |
| where_clause | NVARCHAR(MAX) | Filter condition |
| last_run_date | DATETIME2 | Last execution timestamp |
| last_run_status | NVARCHAR(50) | success, failed, running |
| last_run_message | NVARCHAR(MAX) | Error message or status |
| last_row_count | BIGINT | Rows processed in last run |

### config.json_loader_column_mappings

| Column | Type | Description |
|--------|------|-------------|
| mapping_id | INT | Primary key (identity) |
| config_id | INT | Foreign key to configs |
| column_name | NVARCHAR(255) | Output column name |
| json_path | NVARCHAR(1000) | JSONPath expression |
| data_type | NVARCHAR(50) | STRING, INTEGER, etc. |
| ordinal_position | INT | Column order |

## Migration from JSON Files

If you're currently using V2 (JSON file-based configs):

1. Run the SQL script to create tables
2. Insert your existing configs using the sample INSERT statements
3. Test with the V3 notebook
4. Once verified, switch to V3 for production use

Both systems can coexist - you can use V2 for some configs and V3 for others.

## Example: Complete Config Setup

```sql
-- 1. Create a new config
INSERT INTO config.json_loader_configs (
    config_name, enabled, source_path, target_table,
    load_mode, created_by
)
VALUES (
    'SALES_DATA', 1, 'Files/sales/*.json',
    'SALES_FACT', 'merge', 'DataTeam'
);

DECLARE @config_id INT = SCOPE_IDENTITY();

-- 2. Add column mappings
INSERT INTO config.json_loader_column_mappings (config_id, column_name, json_path, data_type, ordinal_position)
VALUES
    (@config_id, 'sale_id', '$.id', 'STRING', 1),
    (@config_id, 'customer_id', '$.customer.id', 'STRING', 2),
    (@config_id, 'amount', '$.amount', 'DOUBLE', 3),
    (@config_id, 'sale_date', '$.date', 'TIMESTAMP', 4);

-- 3. Set merge keys for upsert behavior
UPDATE config.json_loader_configs
SET merge_keys = 'sale_id'
WHERE config_id = @config_id;

-- 4. Verify
SELECT c.config_name, COUNT(*) as column_count
FROM config.json_loader_configs c
JOIN config.json_loader_column_mappings cm ON c.config_id = cm.config_id
WHERE c.config_id = @config_id
GROUP BY c.config_name;
```

Now run the V3 notebook with `config_name = "SALES_DATA"` and it will process the data!
