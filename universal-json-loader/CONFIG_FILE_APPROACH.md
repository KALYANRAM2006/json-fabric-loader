# Config File Approach - Better Alternative to Database Table

## 🎯 Why Use Config Files Instead of Database Tables?

### ✅ **Advantages of JSON Config Files:**

1. **No Database Schema Issues**
   - No PRIMARY KEY, IDENTITY, or DEFAULT constraint problems
   - No precision specifications needed (DATETIME2)
   - Works across all Fabric environments

2. **Easy to Edit**
   - Simple text file - edit in any editor
   - No SQL INSERT/UPDATE statements needed
   - Copy/paste configurations easily

3. **Version Control**
   - Track changes in Git
   - See configuration history
   - Rollback changes easily

4. **Portable**
   - Works in any environment
   - Easy to migrate between workspaces
   - Share configs with team members

5. **Simpler Testing**
   - Just edit the JSON file
   - No database connection needed for config changes
   - Toggle `enabled: true/false` instantly

### ❌ **Disadvantages of Database Table:**

1. Schema compatibility issues (as you experienced)
2. Requires warehouse connection for config changes
3. Harder to version control
4. More complex to backup and restore
5. Requires SQL knowledge to modify

---

## 📁 File Structure

```
Lakehouse/
└── Files/
    └── configs/
        └── loader_configs.json  ← Your configuration file
    └── queue_data/
        └── queue_8536_GI_MD_*.json  ← Your data files
```

---

## 🚀 Quick Start with Config Files

### Step 1: Upload Config File to Lakehouse

1. **Create folder** in your Lakehouse: `Files/configs/`
2. **Upload** `loader_configs.json` to that folder
3. Done! No database table creation needed.

### Step 2: Edit Configuration

Edit `loader_configs.json` to add your configs:

```json
{
  "configurations": [
    {
      "config_name": "test_queue_data",
      "enabled": true,
      "source": {
        "path": "Files/queue_data/queue_8536_GI_MD_*.json",
        "type": "lakehouse",
        "is_array": false,
        "multiline": true
      },
      "target": {
        "schema": "dbo",
        "table": "QUEUE_DATA_TEST"
      },
      "load_strategy": {
        "mode": "overwrite",
        "merge_keys": null
      },
      "column_mapping": [
        {
          "json_path": "$.queue_id",
          "column_name": "QUEUE_ID",
          "data_type": "STRING"
        }
      ]
    }
  ]
}
```

### Step 3: Upload Notebook

Upload `Universal_JSON_Loader_V2.ipynb` to your Fabric workspace.

### Step 4: Run It

```python
# In notebook parameters:
config_name = "test_queue_data"
load_all = False
dry_run = True  # Test first!
config_file = "Files/configs/loader_configs.json"
```

Run the notebook - that's it!

---

## 📝 Adding New Configurations

### Option 1: Edit the JSON File Directly

Just add a new object to the `configurations` array:

```json
{
  "configurations": [
    {
      "config_name": "my_new_config",
      "enabled": true,
      ...
    },
    {
      "config_name": "another_config",
      "enabled": false,
      ...
    }
  ]
}
```

### Option 2: Download, Edit, Re-upload

1. Download `loader_configs.json` from Lakehouse
2. Edit locally (use VS Code for JSON validation)
3. Upload back to Lakehouse
4. Run notebook

---

## 🔧 Configuration Format

### Basic Structure

```json
{
  "config_name": "unique_name_here",
  "enabled": true,
  "source": {
    "path": "Files/path/to/file.json",
    "type": "lakehouse",
    "is_array": false,
    "multiline": true
  },
  "target": {
    "schema": "dbo",
    "table": "TARGET_TABLE_NAME"
  },
  "load_strategy": {
    "mode": "overwrite",
    "merge_keys": null
  },
  "column_mapping": [
    {
      "json_path": "$.field_name",
      "column_name": "COLUMN_NAME",
      "data_type": "STRING"
    }
  ],
  "transformations": {
    "where_clause": null,
    "custom_transforms": null
  },
  "schedule": {
    "frequency": "manual"
  }
}
```

### Field Explanations

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `config_name` | String | Unique identifier | `"test_queue_data"` |
| `enabled` | Boolean | Enable/disable config | `true` or `false` |
| `source.path` | String | Lakehouse file path | `"Files/data/*.json"` |
| `source.is_array` | Boolean | Root is array? | `true` for `[{...}]`, `false` for `{...}` |
| `source.multiline` | Boolean | Multiline JSON? | Usually `true` |
| `target.schema` | String | Target schema | `"dbo"` |
| `target.table` | String | Target table name | `"MY_TABLE"` |
| `load_strategy.mode` | String | Load mode | `"overwrite"`, `"append"`, `"merge"` |
| `load_strategy.merge_keys` | Array | Keys for merge | `["id", "date"]` or `null` |
| `transformations.where_clause` | String | Filter condition | `"date >= '2024-01-01'"` or `null` |

---

## 🎯 Common Use Cases

### Use Case 1: Simple Overwrite Load

```json
{
  "config_name": "daily_snapshot",
  "enabled": true,
  "source": {
    "path": "Files/snapshots/latest.json",
    "is_array": true,
    "multiline": true
  },
  "target": {
    "table": "DAILY_SNAPSHOT"
  },
  "load_strategy": {
    "mode": "overwrite"
  },
  "column_mapping": [...]
}
```

### Use Case 2: Incremental Merge

```json
{
  "config_name": "orders_incremental",
  "enabled": true,
  "source": {
    "path": "Files/orders/*.json",
    "is_array": true
  },
  "target": {
    "table": "ORDERS"
  },
  "load_strategy": {
    "mode": "merge",
    "merge_keys": ["order_id"]
  },
  "column_mapping": [...]
}
```

### Use Case 3: Append with Filter

```json
{
  "config_name": "recent_events",
  "enabled": true,
  "source": {
    "path": "Files/events/*.json",
    "is_array": true
  },
  "target": {
    "table": "EVENTS"
  },
  "load_strategy": {
    "mode": "append"
  },
  "transformations": {
    "where_clause": "event_date >= DATEADD(day, -7, GETDATE())"
  },
  "column_mapping": [...]
}
```

### Use Case 4: Multiple Configs at Once

```json
{
  "configurations": [
    {
      "config_name": "config_1",
      "enabled": true,
      ...
    },
    {
      "config_name": "config_2",
      "enabled": true,
      ...
    },
    {
      "config_name": "config_3",
      "enabled": false,
      ...
    }
  ]
}
```

Then run with `load_all = True` to process all enabled configs.

---

## 🔄 Workflow Comparison

### Database Table Approach ❌
1. Write SQL CREATE TABLE (deal with Fabric limitations)
2. Write SQL INSERT for each config
3. Fix schema errors
4. Run notebook
5. To change config: Write SQL UPDATE statement
6. No version control

### Config File Approach ✅
1. Upload JSON file to Lakehouse
2. Edit JSON file (add/modify configs)
3. Run notebook
4. To change config: Edit JSON file
5. Version control with Git

---

## 💡 Pro Tips

### 1. Validate JSON Before Upload
Use a JSON validator (like VS Code or jsonlint.com) to check syntax.

### 2. Keep Disabled Configs as Examples
```json
{
  "config_name": "example_template",
  "enabled": false,
  ...
}
```

### 3. Use Descriptive Names
- Good: `"queue_data_daily"`, `"orders_incremental"`
- Bad: `"config1"`, `"test"`

### 4. Start with Dry Run
Always test with `dry_run = True` first!

### 5. Organize by Purpose
```json
{
  "configurations": [
    // Daily loads
    {...},
    {...},

    // Hourly incremental
    {...},
    {...},

    // Ad-hoc/testing
    {...}
  ]
}
```

---

## 🆚 When to Use Each Approach

### Use Config Files When:
- ✅ You want simplicity
- ✅ You need version control
- ✅ You're avoiding Fabric SQL limitations
- ✅ You want easy backup/restore
- ✅ You have <100 configurations
- ✅ Configs change frequently

### Use Database Table When:
- ✅ You need programmatic config updates
- ✅ You have >100 configurations
- ✅ You want run history tracking in DB
- ✅ You need to query configs with SQL
- ✅ Multiple systems need to access configs
- ✅ You have strict database-centric architecture

---

## 🚀 Migration Path

Already using database table? Easy to migrate:

### Step 1: Export Configs to JSON

```sql
-- In your warehouse, export configs
SELECT
    CONFIG_NAME,
    SOURCE_PATH,
    TARGET_TABLE,
    LOAD_MODE,
    COLUMN_MAPPING,
    ...
FROM dbo.JSON_LOADER_CONFIG
WHERE ENABLED = 1;
```

### Step 2: Convert to JSON Format
Copy the results and format as JSON (or use a script).

### Step 3: Upload JSON File
Upload to `Files/configs/loader_configs.json`

### Step 4: Switch Notebooks
Use `Universal_JSON_Loader_V2.ipynb` instead.

### Step 5: Decommission Table
Once confirmed working, drop the old table.

---

## 📚 Files Provided

| File | Purpose |
|------|---------|
| `loader_configs.json` | Your configuration file (edit this!) |
| `Universal_JSON_Loader_V2.ipynb` | Notebook for config file approach |
| `universal_json_loader_v2.py` | Python script version |
| `CONFIG_FILE_APPROACH.md` | This guide |

---

## ✅ Testing Checklist

- [ ] `loader_configs.json` uploaded to `Files/configs/`
- [ ] Config file has valid JSON syntax
- [ ] At least one config has `enabled: true`
- [ ] Source paths match your Lakehouse structure
- [ ] Column mappings match your JSON structure
- [ ] Notebook uploaded to workspace
- [ ] First test with `dry_run = True`
- [ ] Preview data looks correct
- [ ] Actual load with `dry_run = False`
- [ ] Data verified in warehouse table

---

## 🎉 Summary

**Config files are simpler, more portable, and easier to manage than database tables** - especially in Microsoft Fabric where SQL constraints cause issues.

Use the V2 approach for a smoother experience! 🚀
