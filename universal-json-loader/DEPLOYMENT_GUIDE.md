# Universal JSON Loader - Deployment Guide

Step-by-step guide to deploy and configure the Universal JSON Loader in Microsoft Fabric.

## Prerequisites

- [ ] Microsoft Fabric workspace with:
  - Lakehouse (for JSON files)
  - Warehouse (for target tables)
- [ ] Access to create notebooks and pipelines
- [ ] Sample JSON files in Lakehouse

## 🚀 Deployment Steps

### Step 1: Create Configuration Table (5 minutes)

1. Open your Fabric Warehouse SQL editor
2. Run the DDL from `config_schema.sql`:

```sql
CREATE TABLE dbo.JSON_LOADER_CONFIG (
    CONFIG_ID           INT IDENTITY(1,1) PRIMARY KEY,
    CONFIG_NAME         VARCHAR(200) NOT NULL UNIQUE,
    SOURCE_PATH         VARCHAR(1000) NOT NULL,
    TARGET_TABLE        VARCHAR(128) NOT NULL,
    -- ... (see config_schema.sql for complete definition)
);
```

3. Verify table creation:

```sql
SELECT * FROM dbo.JSON_LOADER_CONFIG;
```

### Step 2: Upload Universal Loader Notebook (3 minutes)

1. In Fabric workspace, click **New** → **Notebook**
2. Click **Upload** and select `Universal_JSON_Loader.ipynb`
3. Rename if needed (e.g., `Universal_JSON_Loader`)
4. Attach to your Lakehouse:
   - Click **Add Lakehouse** in left panel
   - Select your lakehouse
5. Configure Warehouse connection:
   - In notebook, ensure Warehouse SQL endpoint is available
   - No additional config needed - notebook auto-detects

### Step 3: Add Your First Configuration (5 minutes)

#### Option A: Using SQL

```sql
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, LOAD_MODE, COLUMN_MAPPING, ENABLED)
VALUES (
    'test_load',
    'Files/raw/your_file.json',
    'YOUR_TARGET_TABLE',
    'overwrite',
    '[
        {"json_path": "$.id", "column_name": "ID", "data_type": "BIGINT"},
        {"json_path": "$.name", "column_name": "NAME", "data_type": "STRING"}
    ]',
    1
);
```

#### Option B: Using Python (in notebook)

```python
from config_manager import ConfigManager

mgr = ConfigManager()
mgr.add_config(
    config_name='test_load',
    source_path='Files/raw/your_file.json',
    target_table='YOUR_TARGET_TABLE',
    column_mapping=[
        {'json_path': '$.id', 'column_name': 'ID', 'data_type': 'BIGINT'},
        {'json_path': '$.name', 'column_name': 'NAME', 'data_type': 'STRING'}
    ]
)
```

### Step 4: Test the Configuration (5 minutes)

1. Open Universal Loader notebook
2. Set parameters:

```python
config_name = "test_load"
load_all = False
dry_run = True  # IMPORTANT: Test first!
```

3. Run the notebook
4. Review output:
   - ✓ Check record counts
   - ✓ Verify schema mapping
   - ✓ Preview data
5. If everything looks good, set `dry_run = False` and run again

### Step 5: Schedule with Data Pipeline (Optional - 10 minutes)

1. Create new **Data Pipeline** in Fabric
2. Add **Notebook** activity
3. Configure:
   - **Notebook**: Select `Universal_JSON_Loader`
   - **Parameters**:
     ```json
     {
       "config_name": "test_load",
       "load_all": false,
       "dry_run": false
     }
     ```
4. Add **Schedule**:
   - Daily at specific time, or
   - On file arrival event
5. Save and activate pipeline

## 📋 Configuration Template

Use this template when adding new JSON sources:

```sql
INSERT INTO dbo.JSON_LOADER_CONFIG
(
    CONFIG_NAME,        -- Unique identifier (e.g., 'customers_daily')
    SOURCE_PATH,        -- Lakehouse path (e.g., 'Files/raw/customers/*.json')
    TARGET_SCHEMA,      -- Schema name (default: 'dbo')
    TARGET_TABLE,       -- Table name (e.g., 'CUSTOMERS')
    LOAD_MODE,          -- 'overwrite', 'append', or 'merge'
    MERGE_KEYS,         -- Required for merge mode (e.g., 'customer_id')
    COLUMN_MAPPING,     -- JSON array of column mappings (see below)
    WHERE_CLAUSE,       -- Optional filter (e.g., 'order_date >= DATEADD(day, -30, GETDATE())')
    IS_ARRAY,           -- 1 if JSON root is array, 0 if single object
    MULTILINE,          -- 1 for multiline JSON, 0 for single-line
    ENABLED             -- 1 to enable, 0 to disable
)
VALUES (
    'your_config_name',
    'Files/raw/your_path.json',
    'dbo',
    'YOUR_TABLE',
    'overwrite',
    NULL,
    '[
        {"json_path": "$.field1", "column_name": "COLUMN1", "data_type": "STRING"},
        {"json_path": "$.nested.field2", "column_name": "COLUMN2", "data_type": "BIGINT"}
    ]',
    NULL,
    1,
    1,
    1
);
```

## 🎯 Common Patterns

### Pattern 1: Daily Full Refresh

```sql
-- Load complete dataset daily, replacing all data
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, LOAD_MODE, COLUMN_MAPPING)
VALUES (
    'products_daily_refresh',
    'Files/raw/products/products.json',
    'PRODUCTS',
    'overwrite',  -- Replaces all data
    '[...]'
);
```

**Schedule**: Daily at 2 AM

### Pattern 2: Incremental Append

```sql
-- Append new records daily
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, LOAD_MODE, WHERE_CLAUSE, COLUMN_MAPPING)
VALUES (
    'transactions_incremental',
    'Files/raw/transactions/*.json',
    'TRANSACTIONS',
    'append',  -- Adds to existing data
    'transaction_date = CAST(GETDATE() AS DATE)',  -- Today only
    '[...]'
);
```

**Schedule**: Hourly

### Pattern 3: Upsert (Merge)

```sql
-- Update existing, insert new
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, LOAD_MODE, MERGE_KEYS, COLUMN_MAPPING)
VALUES (
    'customers_upsert',
    'Files/raw/customers/*.json',
    'CUSTOMERS',
    'merge',  -- Updates + inserts
    'customer_id',  -- Key to match on
    '[...]'
);
```

**Schedule**: Every 15 minutes

## 🔍 Troubleshooting

### Issue: "Table not found"

**Solution**: Ensure warehouse is attached to notebook and table exists

```sql
-- Check if table exists
SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'YOUR_TABLE';

-- Create table if needed
CREATE TABLE dbo.YOUR_TABLE (
    ID BIGINT,
    NAME VARCHAR(255)
);
```

### Issue: "Column mapping failed"

**Solution**: Verify JSON path matches your data structure

```python
# Test JSON structure first
df = spark.read.json("Files/raw/your_file.json")
df.printSchema()
df.show(5)
```

### Issue: "Merge failed - table doesn't exist"

**Solution**: For merge mode, table must exist first. Run with `overwrite` mode once to create it.

### Issue: "Permission denied"

**Solution**: Ensure notebook has access to both Lakehouse and Warehouse

### Issue: Configuration not running

**Solution**: Check ENABLED flag

```sql
SELECT CONFIG_NAME, ENABLED FROM dbo.JSON_LOADER_CONFIG;

-- Enable if needed
UPDATE dbo.JSON_LOADER_CONFIG SET ENABLED = 1 WHERE CONFIG_NAME = 'your_config';
```

## 📊 Monitoring Dashboard

Create a monitoring view:

```sql
CREATE VIEW dbo.VW_JSON_LOADER_STATUS AS
SELECT
    CONFIG_NAME,
    SOURCE_PATH,
    TARGET_TABLE,
    LOAD_MODE,
    LAST_RUN_TIME,
    LAST_RUN_STATUS,
    CASE
        WHEN LAST_RUN_STATUS = 'Success' THEN '✅'
        WHEN LAST_RUN_STATUS = 'Failed' THEN '❌'
        ELSE '⏸️'
    END AS STATUS_ICON,
    LAST_ERROR_MESSAGE,
    ENABLED
FROM dbo.JSON_LOADER_CONFIG
WHERE ENABLED = 1
ORDER BY LAST_RUN_TIME DESC;

-- View dashboard
SELECT * FROM dbo.VW_JSON_LOADER_STATUS;
```

## 🔄 Migration from Existing Notebooks

If you have existing JSON loading notebooks:

1. **Inventory**: List all notebooks and their JSON sources
2. **Extract configs**: Document source paths, target tables, column mappings
3. **Create configs**: Insert into JSON_LOADER_CONFIG table
4. **Test**: Run with dry_run=True first
5. **Verify**: Compare row counts with old method
6. **Switch**: Update pipelines to use Universal Loader
7. **Decommission**: Archive old notebooks

Example migration script:

```python
# Old notebook logic
df = spark.read.json("Files/raw/customers.json")
df = df.select(
    col("customer_id").alias("CUSTOMER_ID"),
    col("name").alias("NAME")
)
df.write.format("delta").mode("overwrite").saveAsTable("dbo.CUSTOMERS")

# Becomes one config:
mgr.add_config(
    config_name='customers_daily',
    source_path='Files/raw/customers.json',
    target_table='CUSTOMERS',
    column_mapping=[
        {'json_path': '$.customer_id', 'column_name': 'CUSTOMER_ID', 'data_type': 'BIGINT'},
        {'json_path': '$.name', 'column_name': 'NAME', 'data_type': 'STRING'}
    ],
    load_mode='overwrite'
)
```

## ✅ Post-Deployment Checklist

- [ ] Config table created in Warehouse
- [ ] Universal Loader notebook uploaded and tested
- [ ] At least one configuration added
- [ ] Test configuration executed successfully (dry run)
- [ ] Production load tested (actual data loaded)
- [ ] Data Pipeline created (if scheduling needed)
- [ ] Monitoring queries saved
- [ ] Team trained on adding new configurations
- [ ] Documentation shared

## 📞 Support

For issues or questions:
- Check troubleshooting section above
- Review logs in notebook execution history
- Query `LAST_ERROR_MESSAGE` in config table
- Contact: [Your team/contact info]

## 🎓 Training Resources

### For Data Engineers
- How to add new JSON sources
- Column mapping syntax
- Load mode selection
- Troubleshooting guide

### For Analysts
- How to query config table
- How to monitor load status
- How to request new data sources

### For Developers
- How to extend config_manager.py
- How to add custom transformations
- How to contribute improvements
