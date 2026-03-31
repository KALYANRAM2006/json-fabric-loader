# Universal JSON Loader Integration

## 🎯 Overview

The **JSON-to-Fabric Pipeline Builder** now includes a **Universal JSON Loader Configuration Generator**! This feature allows you to visually create configurations for the Universal JSON Loader instead of manually editing JSON files.

## 🆕 What's New

### **Visual Configuration Generator**

Instead of manually creating `loader_configs.json` files, you can now:

1. **Load Sample JSON** → Parse and analyze your JSON structure
2. **Select Columns** → Visually pick which fields to map
3. **Configure Loading** → Set table name, load mode, merge keys
4. **Preview Transformation** → See exactly how your data will look
5. **Generate & Download** → Get a ready-to-use `loader_configs.json`
6. **Deploy to Lakehouse** → Upload directly to your Fabric workspace

---

## 🚀 Quick Start

### Option 1: Use the Web UI (Recommended)

1. **Start the app**:
   ```bash
   cd json-fabric-loader
   cd backend
   python run.py
   ```

2. **Open** `http://localhost:5002` in your browser

3. **Follow the wizard**:
   - Step 1: **JSON Input** → Paste or upload your sample JSON
   - Step 2: **Select Columns** → Choose which fields to map
   - Step 3: **Configure** → Set source path, target table, load mode
   - Step 4: **Preview & Deploy** → Choose **"Universal JSON Loader Config"** mode

4. **In the Universal Loader mode**:
   - Enter a configuration name (e.g., `queue_data_daily`)
   - Click **"Generate Configuration"**
   - Preview the transformed data in a table
   - Download the `loader_configs.json` file
   - Upload to your Lakehouse at `Files/configs/`

5. **Run the Universal Loader**:
   - Upload the `Universal_JSON_Loader_V2.ipynb` notebook
   - Set `config_name = "queue_data_daily"`
   - Run the notebook!

---

## 📊 How It Works

### Architecture

```
┌─────────────────────────────────────────────┐
│   JSON-to-Fabric Pipeline Builder (Web UI) │
│   - Upload JSON                             │
│   - Visual column selection                 │
│   - Configure mappings                      │
└───────────────┬─────────────────────────────┘
                │
                ↓
┌─────────────────────────────────────────────┐
│   Universal Loader Config Generator         │
│   - Generates loader_configs.json           │
│   - Validates configurations                │
│   - Previews data transformations           │
└───────────────┬─────────────────────────────┘
                │
                ↓
┌─────────────────────────────────────────────┐
│   loader_configs.json                       │
│   {                                          │
│     "configurations": [{                     │
│       "config_name": "queue_data",           │
│       "source": {...},                       │
│       "target": {...},                       │
│       "column_mapping": [...]                │
│     }]                                       │
│   }                                          │
└───────────────┬─────────────────────────────┘
                │
                ↓
┌─────────────────────────────────────────────┐
│   Universal JSON Loader (Fabric Notebook)   │
│   - Reads loader_configs.json               │
│   - Processes JSON files                    │
│   - Loads to Warehouse                      │
└─────────────────────────────────────────────┘
```

---

## 🎯 Use Cases

### Use Case 1: Queue Data from API

**Scenario**: You receive queue analytics JSON files daily from an API.

**Traditional Approach**:
1. Manually create notebook for each JSON structure
2. Update notebook when JSON structure changes
3. Maintain multiple notebooks for different endpoints

**With Universal Loader + Config Generator**:
1. Upload one sample JSON file to the web UI
2. Select columns visually
3. Generate configuration in seconds
4. Reuse same Universal Loader notebook for all future loads
5. Just update config when structure changes

**Time Saved**: 90% - from hours to minutes

---

### Use Case 2: Multiple Related JSON Files

**Scenario**: You have customer, orders, and products JSON files.

**Traditional Approach**:
1. Create 3 separate notebooks
2. Deploy each one individually
3. Schedule 3 different pipelines
4. Maintain code in 3 places

**With Universal Loader + Config Generator**:
1. Use the web UI to create 3 configurations
2. Download one `loader_configs.json` file with all 3 configs
3. Use ONE Universal Loader notebook
4. Schedule once, loads all three tables
5. All configs in one place

**Benefits**:
- ✅ Single notebook to maintain
- ✅ Consistent error handling
- ✅ Centralized configuration
- ✅ Easier to add new sources

---

## 🔧 API Endpoints

The integration adds new backend endpoints:

### 1. Generate Configuration
```http
POST /api/universal-loader/generate-config
```

**Request**:
```json
{
  "config_name": "queue_data",
  "source_path": "Files/queue_data/*.json",
  "target_table": "QUEUE_DATA",
  "target_schema": "dbo",
  "selected_columns": [
    {
      "path": "$.queue_id",
      "name": "queue_id",
      "alias": "QUEUE_ID",
      "spark_type": "StringType"
    }
  ],
  "load_mode": "overwrite",
  "is_array": false,
  "multiline": true
}
```

**Response**:
```json
{
  "config": {
    "config_name": "queue_data",
    "enabled": true,
    "source": {...},
    "target": {...},
    "column_mapping": [...]
  }
}
```

### 2. Preview Transformation
```http
POST /api/universal-loader/preview-transform
```

Shows how data will look after transformation.

### 3. Generate Config File
```http
POST /api/universal-loader/generate-config-file
```

Combines multiple configurations into one file.

### 4. Download Config
```http
POST /api/universal-loader/download-config
```

Downloads the `loader_configs.json` file.

---

## 📁 File Structure

```
json-fabric-loader/
├── backend/
│   ├── app/
│   │   ├── services/
│   │   │   ├── universal_loader_config.py  ← NEW! Config generator service
│   │   │   └── ...
│   │   └── routes.py  ← Updated with new endpoints
│   └── ...
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── UniversalLoaderConfig.jsx  ← NEW! UI component
│   │   │   └── ...
│   │   ├── services/
│   │   │   └── api.js  ← Updated with new API calls
│   │   └── App.jsx  ← Updated with mode selector
│   └── ...
└── universal-json-loader/  ← Universal Loader files
    ├── loader_configs.json
    ├── Universal_JSON_Loader_V2.ipynb
    ├── universal_json_loader_v2.py
    └── ...
```

---

## 💡 Advanced Features

### 1. Merge Multiple Configs

If you already have a `loader_configs.json` file, the generator can merge new configs with existing ones:

```javascript
// In the UI, upload existing config file
// New configs will be added or updated automatically
```

### 2. Data Preview

Before generating the config, preview how your data will be transformed:

- See column names
- Check data types
- Verify nested field extraction
- Spot any issues early

### 3. Validation

All configurations are validated before generation:

- Required fields checked
- Merge keys validated
- Source paths verified
- Column mappings confirmed

### 4. Test Code Generation

Generate PySpark test code to try your configuration:

```python
# Automatically generated test cell
source_path = "Files/queue_data/*.json"
df = spark.read.option("multiline", "true").json(source_path)
# ... column mapping code ...
result_df.show(10)
```

---

## 🎨 UI Features

### Mode Selector

In Step 4 (Preview & Deploy), choose between two modes:

1. **Generate & Deploy Notebook** (Original)
   - Creates a custom PySpark notebook
   - Deploys to Fabric workspace
   - One notebook per JSON structure

2. **Universal JSON Loader Config** (New!)
   - Generates configuration file
   - Uses Universal Loader notebook
   - One notebook for all JSONs

### Visual Preview Table

See your transformed data in a clean table view:

| QUEUE_ID | QUEUE_NAME | TOTAL_CONVERSATIONS |
|----------|------------|---------------------|
| abc-123  | GI_MD      | 53                  |
| def-456  | GI_PROC    | 42                  |

### Download & Copy

- **Download**: Get `loader_configs.json` file
- **Copy**: Copy JSON to clipboard
- **Instructions**: Step-by-step deployment guide

---

## 🔄 Workflow Comparison

### Traditional Approach

```
Upload JSON → Parse → Select Columns → Configure
    ↓
Generate Notebook → Deploy Notebook → Schedule Pipeline
    ↓
Repeat for each JSON structure 😰
```

### With Universal Loader Config Generator

```
Upload JSON → Parse → Select Columns → Configure
    ↓
Generate Config → Download loader_configs.json
    ↓
Upload to Lakehouse → Run Universal Loader notebook
    ↓
Done! Same notebook for all JSONs 🎉
```

---

## 📚 Related Documentation

- [Universal JSON Loader - QUICK_START.md](../universal-json-loader/QUICK_START.md)
- [Universal JSON Loader - CONFIG_FILE_APPROACH.md](../universal-json-loader/CONFIG_FILE_APPROACH.md)
- [Universal JSON Loader - TESTING_GUIDE.md](../universal-json-loader/TESTING_GUIDE.md)

---

## 🐛 Troubleshooting

### Issue: Config not validating

**Error**: "Config validation failed"

**Solution**: Check that:
- `config_name` is unique and not empty
- `source_path` is specified
- `target_table` is specified
- At least one column is selected
- If `load_mode` is "merge", `merge_keys` are provided

### Issue: Preview shows wrong data

**Problem**: Nested fields not extracted correctly

**Solution**:
1. Check `is_array` setting (should be `false` for object roots)
2. Verify JSON paths use correct format (`$.parent.child`)
3. Use the schema tree to verify paths

### Issue: Can't download config

**Problem**: Download button doesn't work

**Solution**:
1. Make sure config is generated first (click "Generate Configuration")
2. Check browser console for errors
3. Try copying JSON and saving manually

---

## 🎓 Examples

### Example 1: Simple Queue Data

**Input JSON**:
```json
{
  "queue_id": "abc-123",
  "queue_name": "GI_MD",
  "total_conversations": 53
}
```

**Generated Config**:
```json
{
  "config_name": "queue_data",
  "enabled": true,
  "source": {
    "path": "Files/queue_data/*.json",
    "type": "lakehouse",
    "is_array": false,
    "multiline": true
  },
  "target": {
    "schema": "dbo",
    "table": "QUEUE_DATA"
  },
  "load_strategy": {
    "mode": "overwrite",
    "merge_keys": null
  },
  "column_mapping": [
    {"json_path": "$.queue_id", "column_name": "QUEUE_ID", "data_type": "STRING"},
    {"json_path": "$.queue_name", "column_name": "QUEUE_NAME", "data_type": "STRING"},
    {"json_path": "$.total_conversations", "column_name": "TOTAL_CONVERSATIONS", "data_type": "BIGINT"}
  ]
}
```

### Example 2: Nested Customer Data with Merge

**Input JSON**:
```json
{
  "customer": {
    "id": 12345,
    "profile": {
      "name": "John Doe",
      "email": "john@example.com"
    }
  },
  "last_updated": "2024-03-20T10:00:00Z"
}
```

**Configuration in UI**:
- Config Name: `customers_incremental`
- Source Path: `Files/customers/*.json`
- Target Table: `CUSTOMERS`
- Load Mode: `merge`
- Merge Keys: `customer_id`

**Generated Config** (automatically handles nested paths):
```json
{
  "config_name": "customers_incremental",
  "load_strategy": {
    "mode": "merge",
    "merge_keys": ["customer_id"]
  },
  "column_mapping": [
    {"json_path": "$.customer.id", "column_name": "CUSTOMER_ID", "data_type": "BIGINT"},
    {"json_path": "$.customer.profile.name", "column_name": "NAME", "data_type": "STRING"},
    {"json_path": "$.customer.profile.email", "column_name": "EMAIL", "data_type": "STRING"},
    {"json_path": "$.last_updated", "column_name": "LAST_UPDATED", "data_type": "TIMESTAMP"}
  ]
}
```

---

## 🚦 Next Steps

1. **Try it out**: Run the app and generate your first config
2. **Deploy**: Upload the config to your Lakehouse
3. **Test**: Run the Universal Loader with your new config
4. **Iterate**: Add more configurations as needed
5. **Automate**: Schedule the Universal Loader to run daily/hourly

---

## 🎉 Benefits Summary

| Feature | Before | After |
|---------|--------|-------|
| **Config Creation** | Manual JSON editing | Visual UI + validation |
| **Time to Create** | 15-30 minutes | 2-3 minutes |
| **Error Rate** | High (typos, syntax) | Low (validated) |
| **Preview Data** | Deploy to test | Instant preview |
| **Notebook Count** | N notebooks for N sources | 1 notebook for all |
| **Maintenance** | Update N notebooks | Update 1 config file |
| **Learning Curve** | Know JSON, PySpark, Fabric | Use simple UI |

---

**Result**: JSON-to-Fabric Pipeline Builder is now the easiest way to create Universal JSON Loader configurations! 🚀
