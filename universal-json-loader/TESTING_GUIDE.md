# Universal JSON Loader - Testing Guide

Quick guide to test the Universal JSON Loader with your queue data files.

## 🚀 Quick Start Testing

### Step 1: Create Configuration Table

In your **Fabric Warehouse**, run this SQL:

```sql
-- From config_schema.sql (lines 1-51)
CREATE TABLE dbo.JSON_LOADER_CONFIG (
    CONFIG_ID           INT NOT NULL,
    CONFIG_NAME         VARCHAR(200) NOT NULL,
    SOURCE_PATH         VARCHAR(1000) NOT NULL,
    SOURCE_TYPE         VARCHAR(20),
    IS_ARRAY            BIT,
    MULTILINE           BIT,
    TARGET_SCHEMA       VARCHAR(128),
    TARGET_TABLE        VARCHAR(128) NOT NULL,
    LOAD_MODE           VARCHAR(20),
    MERGE_KEYS          VARCHAR(500),
    COLUMN_MAPPING      VARCHAR(8000),
    WHERE_CLAUSE        VARCHAR(500),
    CUSTOM_TRANSFORMS   VARCHAR(8000),
    ENABLED             BIT,
    SCHEDULE_FREQUENCY  VARCHAR(50),
    LAST_RUN_TIME       DATETIME2(3),
    LAST_RUN_STATUS     VARCHAR(50),
    LAST_ERROR_MESSAGE  VARCHAR(8000),
    CREATED_BY          VARCHAR(100),
    CREATED_DATE        DATETIME2(3),
    UPDATED_BY          VARCHAR(100),
    UPDATED_DATE        DATETIME2(3)
);
```

✅ **Verify:** Run `SELECT * FROM dbo.JSON_LOADER_CONFIG;` — should return 0 rows.

---

### Step 2: Add Test Configuration

Run the INSERT from `TEST_QUEUE_SETUP.sql`:

```sql
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_ID, CONFIG_NAME, SOURCE_PATH, SOURCE_TYPE, IS_ARRAY, MULTILINE,
 TARGET_SCHEMA, TARGET_TABLE, LOAD_MODE, ENABLED, COLUMN_MAPPING, CREATED_BY, CREATED_DATE)
VALUES (
    100,
    'test_queue_data',
    'Files/queue_data/queue_8536_GI_MD_*.json',  -- ADJUST THIS PATH!
    'lakehouse',
    0,
    1,
    'dbo',
    'QUEUE_DATA_TEST',
    'overwrite',
    1,
    '[
        {"json_path": "$.queue_id", "column_name": "QUEUE_ID", "data_type": "STRING"},
        {"json_path": "$.queue_name", "column_name": "QUEUE_NAME", "data_type": "STRING"},
        {"json_path": "$.date_interval", "column_name": "DATE_INTERVAL", "data_type": "STRING"},
        {"json_path": "$.timestamp", "column_name": "TIMESTAMP", "data_type": "TIMESTAMP"},
        {"json_path": "$.total_conversations", "column_name": "TOTAL_CONVERSATIONS", "data_type": "BIGINT"}
    ]',
    CURRENT_USER,
    CAST(SYSDATETIME() AS DATETIME2(3))
);
```

**⚠️ IMPORTANT:** Update the `SOURCE_PATH` to match where you uploaded your JSON files in the Lakehouse!
- If files are in `Files/raw/`: use `'Files/raw/queue_8536_GI_MD_*.json'`
- If in root Files: use `'Files/queue_8536_GI_MD_*.json'`

✅ **Verify:** `SELECT * FROM dbo.JSON_LOADER_CONFIG WHERE CONFIG_NAME = 'test_queue_data';`

---

### Step 3: Upload JSON Files to Lakehouse

1. Go to your **Fabric Lakehouse**
2. Navigate to **Files** folder
3. Create a folder (e.g., `queue_data`)
4. Upload your JSON files:
   - `queue_8536_GI_MD_1892161e-4d8b-4920-a006-84369dbafded_20260311.json`
   - `queue_8536_GI_PROC_99989a48-634c-4bf3-b9fa-0b9b4c4cda62_20260311.json`
   - `queue_8536_GI_MD_1892161e-4d8b-4920-a006-84369dbafded_20260312.json`

✅ **Verify:** You can see the files in Lakehouse Files explorer.

---

### Step 4A: Test Using Notebook (Recommended)

1. **Upload notebook** `Universal_JSON_Loader.ipynb` to your Fabric workspace
2. **Attach to Lakehouse and Warehouse**
3. **Set parameters** (in Cell 1):
   ```python
   config_name = "test_queue_data"
   load_all = False
   dry_run = True  # ⭐ TEST MODE
   ```
4. **Run all cells**

**Expected Output:**
```
🔵 Universal JSON Loader - Starting
Mode: DRY RUN
📋 Found 1 configuration(s) to process

============================================================
🚀 Processing: test_queue_data
============================================================
📖 Reading: Files/queue_data/queue_8536_GI_MD_*.json
✓ Read 3 records
✓ Applied column mapping: 5 columns
🧪 DRY RUN - Would load 3 rows to `dbo`.`QUEUE_DATA_TEST`
Preview of data:
[Shows your data preview]
⏱️ Completed in X.XX seconds
```

✅ **Success:** If you see the preview and no errors!

---

### Step 4B: Test Using ConfigManager (Alternative)

In a **Fabric Notebook**, run:

```python
from config_manager import ConfigManager

mgr = ConfigManager()

# Test the configuration
mgr.test_config('test_queue_data', limit=10)
```

This shows you the data preview without writing to the warehouse.

---

### Step 5: Actual Load (After Dry Run Success)

Once dry run looks good, do the real load:

**In the notebook:**
```python
config_name = "test_queue_data"
load_all = False
dry_run = False  # ⭐ REAL LOAD
```

Run all cells again.

**Expected Output:**
```
💾 Loading to `dbo`.`QUEUE_DATA_TEST` (mode: overwrite)
✅ Successfully loaded 3 rows
```

---

### Step 6: Verify the Data

In your **Warehouse**, query the loaded data:

```sql
-- Check table was created
SELECT * FROM dbo.QUEUE_DATA_TEST;

-- Expected columns:
-- QUEUE_ID, QUEUE_NAME, DATE_INTERVAL, TIMESTAMP, TOTAL_CONVERSATIONS

-- Check row count
SELECT COUNT(*) AS RowCount FROM dbo.QUEUE_DATA_TEST;
-- Should show 3 rows (one per JSON file)

-- Check a sample
SELECT TOP 3 * FROM dbo.QUEUE_DATA_TEST;
```

✅ **Success:** You should see your queue data with 5 columns and 3 rows!

---

### Step 7: Monitor & Troubleshoot

Check the configuration status:

```sql
SELECT
    CONFIG_NAME,
    LAST_RUN_TIME,
    LAST_RUN_STATUS,
    LAST_ERROR_MESSAGE
FROM dbo.JSON_LOADER_CONFIG
WHERE CONFIG_NAME = 'test_queue_data';
```

**If LAST_RUN_STATUS = 'Failed':**
- Check `LAST_ERROR_MESSAGE`
- Verify file paths in Lakehouse
- Check that JSON structure matches column mapping
- Review notebook output for error details

---

## 🎯 Common Issues & Solutions

### Issue: "File not found"
**Solution:** Check the `SOURCE_PATH` in your config matches your Lakehouse folder structure.

```sql
-- Update the path
UPDATE dbo.JSON_LOADER_CONFIG
SET SOURCE_PATH = 'Files/correct_folder/queue_8536_GI_MD_*.json'
WHERE CONFIG_NAME = 'test_queue_data';
```

### Issue: "Column mapping failed"
**Solution:** The JSON structure doesn't match. Use `test_config()` to see actual schema:

```python
mgr.test_config('test_queue_data', limit=1)
# Look at "Source schema" output
```

### Issue: IS_ARRAY setting wrong
- Root is `{"queue_id": "..."}` → `IS_ARRAY = 0`
- Root is `[{"queue_id": "..."}, ...]` → `IS_ARRAY = 1`

Update if needed:
```sql
UPDATE dbo.JSON_LOADER_CONFIG
SET IS_ARRAY = 0  -- or 1
WHERE CONFIG_NAME = 'test_queue_data';
```

---

## 📊 Next Steps After Successful Test

### 1. Add More Configurations
```sql
-- Get next CONFIG_ID
SELECT ISNULL(MAX(CONFIG_ID), 0) + 1 FROM dbo.JSON_LOADER_CONFIG;

-- Add new config with next ID
INSERT INTO dbo.JSON_LOADER_CONFIG (...) VALUES (...);
```

### 2. Load Nested Arrays (Conversations)
The conversations array in your JSON needs special handling. See the `test_queue_conversations` config in `TEST_QUEUE_SETUP.sql` for an example.

### 3. Schedule Regular Loads
Create a Fabric Data Pipeline to run the notebook:
- Daily at 6 AM
- After new files arrive
- On-demand trigger

### 4. Production Deployment
- Move from `overwrite` to `merge` mode for incremental loads
- Set up proper error notifications
- Add data quality checks
- Document your configurations

---

## 🔥 Quick Reference Commands

```python
# In Fabric Notebook

# Test configuration
from config_manager import ConfigManager
mgr = ConfigManager()
mgr.test_config('test_queue_data', limit=10)

# List all configs
mgr.list_configs(enabled_only=True)

# Disable a config
mgr.disable_config('test_queue_data')

# Enable a config
mgr.enable_config('test_queue_data')

# Update a config
mgr.update_config('test_queue_data', load_mode='merge', merge_keys='queue_id')
```

```sql
-- In Warehouse

-- View all configs
SELECT CONFIG_NAME, TARGET_TABLE, ENABLED, LAST_RUN_STATUS
FROM dbo.JSON_LOADER_CONFIG
ORDER BY CONFIG_NAME;

-- View recent runs
SELECT CONFIG_NAME, LAST_RUN_TIME, LAST_RUN_STATUS
FROM dbo.JSON_LOADER_CONFIG
WHERE LAST_RUN_TIME >= DATEADD(day, -7, SYSDATETIME())
ORDER BY LAST_RUN_TIME DESC;

-- Check for failures
SELECT CONFIG_NAME, LAST_ERROR_MESSAGE
FROM dbo.JSON_LOADER_CONFIG
WHERE LAST_RUN_STATUS = 'Failed';
```

---

## ✅ Testing Checklist

- [ ] Configuration table created in Warehouse
- [ ] JSON files uploaded to Lakehouse Files
- [ ] Test config added with correct file path
- [ ] Dry run successful in notebook
- [ ] Data preview looks correct
- [ ] Actual load completed successfully
- [ ] Data verified in target table
- [ ] Configuration status shows 'Success'

---

Happy Testing! 🚀
