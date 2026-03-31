# Universal JSON Loader for Microsoft Fabric

**Metadata-driven, configuration-based JSON loader that eliminates the need for individual ETL notebooks.**

## 🎯 Problem Solved

Instead of creating separate notebooks for each JSON file, maintain all configurations in a single table and use one universal loader program.

## 🏗️ Architecture

```
┌─────────────────────────┐
│ JSON_LOADER_CONFIG      │  ← Configuration Table
│ - Source paths          │
│ - Target tables         │
│ - Column mappings       │
│ - Load strategies       │
└──────────┬──────────────┘
           │
           ↓
┌─────────────────────────┐
│ Universal JSON Loader   │  ← Single Notebook/Program
│ - Reads config          │
│ - Processes any JSON    │
│ - Loads to warehouse    │
└──────────┬──────────────┘
           │
           ↓
┌─────────────────────────┐
│ Warehouse Tables        │  ← Automated Loading
└─────────────────────────┘
```

## 📁 Files

- **`config_schema.sql`** - Configuration table DDL with examples
- **`Universal_JSON_Loader.ipynb`** - Fabric notebook (deploy to workspace)
- **`universal_json_loader.py`** - Python script version
- **`config_manager.py`** - Configuration management utility

## 🚀 Quick Start

### Step 1: Create Configuration Table

Deploy the configuration table to your Fabric Warehouse:

```sql
-- Run config_schema.sql in your warehouse
CREATE TABLE dbo.JSON_LOADER_CONFIG (
    CONFIG_ID INT IDENTITY(1,1) PRIMARY KEY,
    CONFIG_NAME VARCHAR(200) NOT NULL UNIQUE,
    SOURCE_PATH VARCHAR(1000) NOT NULL,
    TARGET_TABLE VARCHAR(128) NOT NULL,
    COLUMN_MAPPING VARCHAR(MAX),
    LOAD_MODE VARCHAR(20) DEFAULT 'overwrite',
    -- ... see config_schema.sql for full schema
);
```

### Step 2: Add Your Configurations

```sql
-- Example: Load customer data
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, LOAD_MODE, COLUMN_MAPPING)
VALUES (
    'customers_daily',
    'Files/raw/customers/customers.json',
    'CUSTOMERS_STG',
    'overwrite',
    '[
        {"json_path": "$.customer_id", "column_name": "CUSTOMER_ID", "data_type": "BIGINT"},
        {"json_path": "$.name", "column_name": "CUSTOMER_NAME", "data_type": "STRING"},
        {"json_path": "$.email", "column_name": "EMAIL", "data_type": "STRING"}
    ]'
);
```

### Step 3: Deploy Universal Loader Notebook

1. Upload `Universal_JSON_Loader.ipynb` to your Fabric workspace
2. Attach to your Lakehouse and Warehouse
3. Run it!

```python
# In the notebook, set parameters:
config_name = "customers_daily"  # Or leave empty for all
load_all = False
dry_run = False  # Set True to test
```

### Step 4: Schedule or Run On-Demand

- **Manual**: Run notebook from Fabric UI
- **Scheduled**: Create Data Pipeline to run notebook daily/hourly
- **Parameterized**: Pass `config_name` from pipeline

## 📝 Configuration Examples

### Example 1: Simple JSON Array → Warehouse

```sql
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, COLUMN_MAPPING, LOAD_MODE)
VALUES (
    'products_daily',
    'Files/raw/products.json',
    'PRODUCTS',
    '[
        {"json_path": "$.product_id", "column_name": "PRODUCT_ID", "data_type": "BIGINT"},
        {"json_path": "$.name", "column_name": "PRODUCT_NAME", "data_type": "STRING"},
        {"json_path": "$.price", "column_name": "PRICE", "data_type": "DECIMAL(18,2)"},
        {"json_path": "$.category", "column_name": "CATEGORY", "data_type": "STRING"}
    ]',
    'overwrite'
);
```

### Example 2: Nested JSON with MERGE

```sql
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, LOAD_MODE, MERGE_KEYS, COLUMN_MAPPING)
VALUES (
    'orders_incremental',
    'Files/raw/orders/*.json',
    'ORDERS',
    'merge',
    'order_id',  -- Keys to match on
    '[
        {"json_path": "$.order_id", "column_name": "ORDER_ID", "data_type": "BIGINT"},
        {"json_path": "$.customer.id", "column_name": "CUSTOMER_ID", "data_type": "BIGINT"},
        {"json_path": "$.customer.name", "column_name": "CUSTOMER_NAME", "data_type": "STRING"},
        {"json_path": "$.order_date", "column_name": "ORDER_DATE", "data_type": "DATE"},
        {"json_path": "$.status", "column_name": "STATUS", "data_type": "STRING"},
        {"json_path": "$.total_amount", "column_name": "TOTAL_AMOUNT", "data_type": "DECIMAL(18,2)"}
    ]'
);
```

### Example 3: Complex Nested with Array Fields

```sql
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, COLUMN_MAPPING, LOAD_MODE)
VALUES (
    'transactions_history',
    'Files/raw/transactions/*.json',
    'TRANSACTIONS',
    '[
        {"json_path": "$.transaction_id", "column_name": "TRANSACTION_ID", "data_type": "STRING"},
        {"json_path": "$.user.id", "column_name": "USER_ID", "data_type": "BIGINT"},
        {"json_path": "$.user.email", "column_name": "USER_EMAIL", "data_type": "STRING"},
        {"json_path": "$.items[*].sku", "column_name": "ITEM_SKUS", "data_type": "ARRAY<STRING>"},
        {"json_path": "$.payment.method", "column_name": "PAYMENT_METHOD", "data_type": "STRING"},
        {"json_path": "$.payment.amount", "column_name": "AMOUNT", "data_type": "DECIMAL(18,2)"}
    ]',
    'append'
);
```

### Example 4: With WHERE Filter

```sql
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, WHERE_CLAUSE, COLUMN_MAPPING, LOAD_MODE)
VALUES (
    'recent_events',
    'Files/raw/events/*.json',
    'EVENTS',
    'event_date >= DATEADD(day, -7, GETDATE())',  -- Last 7 days only
    '[
        {"json_path": "$.event_id", "column_name": "EVENT_ID", "data_type": "STRING"},
        {"json_path": "$.event_type", "column_name": "EVENT_TYPE", "data_type": "STRING"},
        {"json_path": "$.event_date", "column_name": "EVENT_DATE", "data_type": "TIMESTAMP"},
        {"json_path": "$.user_id", "column_name": "USER_ID", "data_type": "BIGINT"}
    ]',
    'append'
);
```

## 🛠️ Using Configuration Manager

For programmatic configuration management, use `config_manager.py`:

```python
from config_manager import ConfigManager

mgr = ConfigManager()

# Add new configuration
mgr.add_config(
    config_name='sales_data',
    source_path='Files/raw/sales/sales_2024.json',
    target_table='SALES',
    column_mapping=[
        {'json_path': '$.sale_id', 'column_name': 'SALE_ID', 'data_type': 'BIGINT'},
        {'json_path': '$.amount', 'column_name': 'AMOUNT', 'data_type': 'DECIMAL(18,2)'},
        {'json_path': '$.sale_date', 'column_name': 'SALE_DATE', 'data_type': 'DATE'}
    ],
    load_mode='append'
)

# List all configurations
mgr.list_configs(enabled_only=True)

# Test configuration (preview data without loading)
mgr.test_config('sales_data', limit=10)

# Update configuration
mgr.update_config('sales_data', load_mode='merge', merge_keys='sale_id')

# Disable/Enable
mgr.disable_config('sales_data')
mgr.enable_config('sales_data')
```

## 🔄 Load Modes

### 1. **Overwrite** (Default)
Replaces all data in target table.

```sql
LOAD_MODE = 'overwrite'
```

### 2. **Append**
Adds new rows to existing table.

```sql
LOAD_MODE = 'append'
```

### 3. **Merge** (Upsert)
Updates existing rows, inserts new rows based on merge keys.

```sql
LOAD_MODE = 'merge',
MERGE_KEYS = 'customer_id,order_date'  -- Composite key
```

## 📊 Monitoring & Troubleshooting

### View Configuration Status

```sql
SELECT
    CONFIG_NAME,
    TARGET_TABLE,
    LAST_RUN_TIME,
    LAST_RUN_STATUS,
    LAST_ERROR_MESSAGE
FROM dbo.JSON_LOADER_CONFIG
WHERE ENABLED = 1
ORDER BY LAST_RUN_TIME DESC;
```

### Check Failed Loads

```sql
SELECT *
FROM dbo.JSON_LOADER_CONFIG
WHERE LAST_RUN_STATUS = 'Failed'
AND ENABLED = 1;
```

### Test Configuration

```python
# In notebook or using config_manager.py
mgr = ConfigManager()
mgr.test_config('your_config_name', limit=10)
```

## 🎯 Benefits

✅ **Single Source of Truth** - All JSON loading configs in one table
✅ **No Code Duplication** - One notebook handles everything
✅ **Easy Maintenance** - Update configs via SQL, no notebook changes
✅ **Centralized Monitoring** - Track all loads in one place
✅ **Dynamic Schema Mapping** - Handle any JSON structure
✅ **Flexible Loading** - Overwrite, append, or merge
✅ **Audit Trail** - Track load history and errors

## 🚦 Running the Loader

### Option 1: Run All Enabled Configs

```python
# In notebook
load_all = True
config_name = ""
```

### Option 2: Run Specific Config

```python
# In notebook
load_all = False
config_name = "customers_daily"
```

### Option 3: From Pipeline

Create a Fabric Data Pipeline with parameters:
- `config_name` = `"customers_daily"`
- `load_all` = `false`

### Option 4: Command Line (Python script)

```bash
# Run specific config
python universal_json_loader.py --config-name "customers_daily"

# Run all enabled
python universal_json_loader.py --all

# Dry run (test mode)
python universal_json_loader.py --config-name "customers_daily" --dry-run
```

## 📋 Best Practices

1. **Start with Dry Run** - Always test new configs with `dry_run=True`
2. **Use Descriptive Names** - `customers_daily`, `orders_incremental`
3. **Document Complex Mappings** - Add comments in config
4. **Monitor Failed Loads** - Query `LAST_RUN_STATUS` regularly
5. **Use Merge for Incremental** - Efficient updates vs full reloads
6. **Partition Large Files** - Use wildcard paths: `Files/raw/data/*.json`
7. **Set WHERE Filters** - Filter at read time for efficiency

## 🔧 Customization

### Add Custom Transformations

Extend the loader to support custom Spark SQL expressions:

```python
# In CUSTOM_TRANSFORMS field (JSON)
{
    "derived_columns": [
        {"expr": "UPPER(customer_name)", "alias": "NAME_UPPER"},
        {"expr": "YEAR(order_date)", "alias": "ORDER_YEAR"}
    ]
}
```

### Add Data Quality Checks

```python
# Add validation before loading
if df.filter(col("customer_id").isNull()).count() > 0:
    raise ValueError("Null customer IDs detected")
```

## 📚 Additional Resources

- [Microsoft Fabric Notebooks](https://learn.microsoft.com/fabric/data-engineering/how-to-use-notebook)
- [Delta Lake Merge](https://docs.delta.io/latest/delta-update.html#upsert-into-a-table-using-merge)
- [PySpark JSON](https://spark.apache.org/docs/latest/sql-data-sources-json.html)

## 🤝 Contributing

To extend this solution:
1. Add new columns to `JSON_LOADER_CONFIG` table
2. Update loader logic in notebook
3. Add tests in `config_manager.py`

## 📄 License

Internal use - Cedars-Sinai Health System
