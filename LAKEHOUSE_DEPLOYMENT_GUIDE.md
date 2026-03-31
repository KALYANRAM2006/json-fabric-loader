# Lakehouse Table-Based Config - Complete Deployment Guide

## 🎯 Overview

This guide shows you how to deploy Universal JSON Loader configurations to **Lakehouse tables** with **guaranteed unique config_ids**.

---

## ✅ What's New

1. **Lakehouse Selector** - Choose workspace and lakehouse for deployment
2. **Auto-Generated Unique IDs** - Config IDs are automatically unique (max + 1)
3. **Pre-Deployment Checks** - SQL includes checks to prevent duplicates
4. **Spark SQL Format** - All SQL is pure Spark SQL (no T-SQL)

---

## 🚀 Step-by-Step Deployment

### Step 1: Access the Web UI

1. Open http://localhost:5173
2. Upload a JSON file or paste JSON data
3. Configure columns and destination settings

### Step 2: Select Lakehouse Tables Option

1. Click the **"Warehouse Tables (V3)"** option card
2. This will show:
   - Workspace selector
   - Lakehouse selector
   - Generate SQL button
   - Deploy to Lakehouse button

### Step 3: Choose Your Lakehouse

1. **Select Workspace** from dropdown (auto-loads your workspaces)
2. **Select Lakehouse** where your config tables exist
   - Tables must already be created: `config.json_loader_configs` and `config.json_loader_column_mappings`
   - If tables don't exist, run `sql/create_config_tables.sql` first

### Step 4: Deploy Configuration

You have **two options**:

#### Option A: Generate SQL (Recommended for First Time)

1. Click **"Generate SQL"** button
2. Review the generated Spark SQL
3. The SQL includes:
   - ✅ Check if config_name already exists
   - ✅ Show current max config_id
   - ✅ Instructions to delete if duplicate
   - ✅ INSERT with auto-generated config_id
4. Copy the SQL
5. Run it in a Lakehouse notebook

#### Option B: Direct Deploy (Coming Soon)

1. Click **"Deploy to Lakehouse"** button
2. System generates SQL and returns it
3. Currently shows the SQL to run manually
4. Future: Will execute via Fabric API automatically

---

## 🔑 Understanding Config ID Generation

### How It Works

The SQL uses this formula for config_id:
```sql
(SELECT COALESCE(MAX(config_id), 0) + 1 FROM config.json_loader_configs)
```

**What this means:**
- If table is empty → config_id = 1
- If max config_id is 5 → new config_id = 6
- If max config_id is 100 → new config_id = 101

### Pre-Deployment Checks

The generated SQL includes these checks:

```sql
-- 1. Check if config_name already exists
SELECT COUNT(*) as exists_count
FROM config.json_loader_configs
WHERE config_name = 'YOUR_CONFIG';

-- 2. Check current max config_id
SELECT COALESCE(MAX(config_id), 0) as current_max_config_id
FROM config.json_loader_configs;
```

**Before running the INSERT:**
1. Run check #1: If exists_count > 0, config already exists
2. Run check #2: Your new config will get (current_max + 1)

---

## ⚠️ Handling Duplicates

### If config_name Already Exists

**Option 1: Delete the Existing Config**
```sql
-- Delete column mappings first
DELETE FROM config.json_loader_column_mappings
WHERE config_id = (
  SELECT config_id FROM config.json_loader_configs
  WHERE config_name = 'YOUR_CONFIG'
);

-- Delete main config
DELETE FROM config.json_loader_configs
WHERE config_name = 'YOUR_CONFIG';
```

**Option 2: Change the Config Name**
- Edit the `config_name` in Cell 2 of the web UI
- Regenerate the SQL with a unique name
- Example: `MY_CONFIG_V2` or `MY_CONFIG_2024_03_26`

---

## 📋 Complete Example Workflow

### 1. Create Config Tables (One-Time Setup)

```sql
-- Run in Lakehouse notebook
CREATE SCHEMA IF NOT EXISTS config;

-- Create main config table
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

-- Create column mappings table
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

### 2. Deploy First Config via Web UI

1. Upload JSON → Configure → Select "Warehouse Tables (V3)"
2. Select workspace: `My Workspace`
3. Select lakehouse: `IK_Genesys`
4. Click "Generate SQL"
5. Copy the SQL

### 3. Run Pre-Deployment Checks

```sql
-- In Lakehouse notebook, run this first:
SELECT COUNT(*) as exists_count
FROM config.json_loader_configs
WHERE config_name = 'MY_FIRST_CONFIG';

-- Result: exists_count = 0 (good, doesn't exist yet)

SELECT COALESCE(MAX(config_id), 0) as current_max_config_id
FROM config.json_loader_configs;

-- Result: current_max_config_id = 0 (table is empty)
-- So your new config will get config_id = 1
```

### 4. Run the INSERT

```sql
-- Paste the generated INSERT statements
INSERT INTO config.json_loader_configs (...)
VALUES (
    (SELECT COALESCE(MAX(config_id), 0) + 1 FROM config.json_loader_configs),
    'MY_FIRST_CONFIG',
    ...
);

-- This will insert with config_id = 1
```

### 5. Deploy Second Config

```sql
-- Check again before deploying second config
SELECT COALESCE(MAX(config_id), 0) as current_max_config_id
FROM config.json_loader_configs;

-- Result: current_max_config_id = 1
-- So your next config will get config_id = 2
```

### 6. Verify All Configs

```sql
SELECT
    config_id,
    config_name,
    target_table,
    enabled,
    created_date
FROM config.json_loader_configs
ORDER BY config_id;
```

---

## 🎓 Best Practices

### 1. Always Run Pre-Deployment Checks
- Prevents duplicate config_names
- Shows what config_id will be assigned
- Helps debug issues

### 2. Use Meaningful Config Names
- ✅ Good: `GENESYS_CONVERSATIONS_PARTICIPANTS`
- ✅ Good: `SALES_DATA_DAILY`
- ❌ Bad: `CONFIG1`, `TEST`, `UNNAMED`

### 3. One Config Per Source File Pattern
- Each unique source path pattern should have its own config
- Example:
  - Config 1: `Files/Genesys/conversations/*/*.json` → GENESYS_CONVERSATIONS
  - Config 2: `Files/Genesys/users*.json` → GENESYS_USERS
  - Config 3: `Files/Genesys/queue*.json` → GENESYS_QUEUE

### 4. Keep Track of Config IDs
```sql
-- Helpful query to see all configs with their IDs
SELECT
    config_id,
    config_name,
    source_path,
    target_table,
    COUNT(cm.mapping_id) as column_count
FROM config.json_loader_configs c
LEFT JOIN config.json_loader_column_mappings cm ON c.config_id = cm.config_id
GROUP BY c.config_id, c.config_name, c.source_path, c.target_table
ORDER BY c.config_id;
```

---

## 🐛 Troubleshooting

### Problem: "config_id already exists"

**Cause:** You tried to insert a config with a config_id that's already used.

**Solution:**
```sql
-- Check what IDs are in use
SELECT config_id, config_name FROM config.json_loader_configs ORDER BY config_id;

-- The auto-generated ID should always be max + 1
-- If you see a gap (e.g., 1, 2, 5), the next ID will be 6, not 3
```

### Problem: "config_name already exists"

**Cause:** A config with that name is already in the table.

**Solution 1 - Delete it:**
```sql
DELETE FROM config.json_loader_column_mappings
WHERE config_id = (SELECT config_id FROM config.json_loader_configs WHERE config_name = 'DUPLICATE_NAME');

DELETE FROM config.json_loader_configs WHERE config_name = 'DUPLICATE_NAME';
```

**Solution 2 - Use a different name:**
- Change config_name in the web UI
- Regenerate SQL

### Problem: Generated SQL shows config_id = 1 but 1 already exists

**Cause:** The INSERT uses a subquery that evaluates at runtime. The displayed "1" in the SQL is just for illustration.

**How It Actually Works:**
- The SQL text shows: `(SELECT COALESCE(MAX(config_id), 0) + 1 ...)`
- At **execution time**, this evaluates to the actual max + 1
- Even if the SQL text looks like it will insert "1", it will insert the correct next ID

**To Verify:**
```sql
-- Run this BEFORE running the INSERT to see what ID will be used
SELECT COALESCE(MAX(config_id), 0) + 1 as next_config_id
FROM config.json_loader_configs;
```

---

## 📞 Support

If you encounter issues:

1. **Check table existence:**
   ```sql
   SHOW TABLES IN config;
   ```

2. **Verify config data:**
   ```sql
   SELECT * FROM config.json_loader_configs;
   SELECT * FROM config.json_loader_column_mappings;
   ```

3. **Check for conflicts:**
   ```sql
   SELECT config_name, COUNT(*) as count
   FROM config.json_loader_configs
   GROUP BY config_name
   HAVING COUNT(*) > 1;
   ```

---

**Last Updated:** 2026-03-26
**Version:** 3.1 (Lakehouse Deployment with Unique ID Management)
