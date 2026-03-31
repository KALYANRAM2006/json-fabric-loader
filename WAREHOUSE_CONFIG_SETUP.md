# Warehouse Config Management Feature

This feature allows you to save Universal JSON Loader configurations directly to Fabric Warehouse tables from the web application.

## Setup Requirements

### 1. Create Config Tables in Warehouse

First, run the SQL script to create the config tables:

```sql
-- Run this in your Fabric Warehouse
-- File: sql/create_config_tables.sql
```

This creates:
- `config.json_loader_configs` - Main configuration table
- `config.json_loader_column_mappings` - Column mapping details

### 2. Warehouse Connection String

You'll need a connection string to your Fabric Warehouse. Format:

```
Driver={ODBC Driver 18 for SQL Server};Server=<your-server>.datawarehouse.fabric.microsoft.com;Database=<your-warehouse>;Authentication=ActiveDirectoryInteractive;Encrypt=yes;TrustServerCertificate=no
```

**Where to find your connection string:**
1. Open your Fabric Warehouse in the Fabric portal
2. Click "Settings" → "Connection strings"
3. Copy the ODBC connection string
4. Replace `Authentication` parameter as needed (ActiveDirectoryInteractive, ActiveDirectoryPassword, etc.)

### 3. Install Python Dependencies

Add to `requirements.txt`:

```
pyodbc>=4.0.39
```

Install:

```bash
pip install pyodbc
```

**Windows Users:** May need to install [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)

## API Endpoints

### Save Configuration

**POST** `/api/warehouse-config/save`

Request body:
```json
{
  "connection_string": "Driver={ODBC Driver 18 for SQL Server};...",
  "config": {
    "config_name": "MY_CONFIG",
    "enabled": true,
    "source": {
      "type": "lakehouse",
      "path": "Files/data/*.json",
      "multiline": true,
      "is_array": false
    },
    "target": {
      "schema": "dbo",
      "table": "MY_TABLE"
    },
    "load_strategy": {
      "mode": "append",
      "merge_keys": null
    },
    "transformations": {
      "where_clause": null,
      "custom_transforms": null
    },
    "schedule": {
      "frequency": "manual"
    },
    "column_mapping": [
      {
        "column_name": "id",
        "json_path": "$.id",
        "data_type": "STRING"
      }
    ]
  }
}
```

Response:
```json
{
  "success": true,
  "message": "Configuration saved successfully with ID 1",
  "config_id": 1
}
```

### Generate SQL Script (Without Saving)

**POST** `/api/warehouse-config/generate-sql`

Request body:
```json
{
  "config": { /* same config structure as above */ },
  "config_id": 1  // optional, for specific ID
}
```

Response:
```json
{
  "success": true,
  "sql": "-- ============================================================================\n-- Configuration: MY_CONFIG\n-- ============================================================================\n\nINSERT INTO config.json_loader_configs..."
}
```

### List Configurations

**POST** `/api/warehouse-config/list`

Request body:
```json
{
  "connection_string": "Driver={ODBC Driver 18 for SQL Server};..."
}
```

Response:
```json
{
  "success": true,
  "configs": [
    {
      "config_id": 1,
      "config_name": "MY_CONFIG",
      "enabled": true,
      "source_path": "Files/data/*.json",
      "target_table": "dbo.MY_TABLE",
      "load_mode": "append",
      "schedule_frequency": "manual",
      "created_date": "2026-03-26 10:30:00",
      "last_run_date": null,
      "last_run_status": null,
      "last_row_count": null
    }
  ]
}
```

### Get Configuration

**POST** `/api/warehouse-config/get/<config_name>`

Request body:
```json
{
  "connection_string": "Driver={ODBC Driver 18 for SQL Server};..."
}
```

### Delete Configuration

**POST** `/api/warehouse-config/delete/<config_name>`

Request body:
```json
{
  "connection_string": "Driver={ODBC Driver 18 for SQL Server};..."
}
```

## Usage Workflow

### Option 1: Save via API (Programmatic)

```javascript
// After user configures their JSON loader in the UI
const config = {
  config_name: "SALES_DATA",
  enabled: true,
  source: {
    type: "lakehouse",
    path: "Files/sales/*.json",
    multiline: true,
    is_array: false
  },
  target: {
    schema: "dbo",
    table: "SALES_FACT"
  },
  load_strategy: {
    mode: "append"
  },
  schedule: {
    frequency: "daily"
  },
  column_mapping: selectedColumns  // from UI
};

// Save to warehouse
const response = await fetch('/api/warehouse-config/save', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    connection_string: warehouseConnString,
    config: config
  })
});

const result = await response.json();
// result.config_id -> use this in notebook
```

### Option 2: Generate SQL and Run Manually

```javascript
// Generate SQL script
const response = await fetch('/api/warehouse-config/generate-sql', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    config: config
  })
});

const result = await response.json();
// result.sql -> copy and paste into Warehouse query editor
```

## Integration with Notebooks

Once configs are in the warehouse, use the V3 notebook:

1. Attach warehouse to notebook
2. Set config_name parameter
3. Run notebook - it reads from warehouse tables

```python
# In notebook cell 1
config_name = "SALES_DATA"  # Your saved config
warehouse_name = "your_warehouse"
```

## Security Considerations

- **Connection Strings contain credentials** - store securely
- Consider using Azure Key Vault for connection strings
- Use Managed Identity authentication when possible
- Restrict warehouse table permissions appropriately

## Troubleshooting

### "Driver not found" Error

Install Microsoft ODBC Driver 18:
- Windows: https://go.microsoft.com/fwlink/?linkid=2249004
- Linux: https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server

### Connection Timeout

- Check warehouse is not paused
- Verify firewall rules allow connection
- Try increasing connection timeout in connection string: `Connection Timeout=60`

### Authentication Failed

- Use `Authentication=ActiveDirectoryInteractive` for interactive login
- For service principal: `Authentication=ActiveDirectoryServicePrincipal;UID=<client_id>;PWD=<client_secret>`
- For managed identity: `Authentication=ActiveDirectoryMSI`

## Example: Complete Workflow

1. **User creates config in web UI**
   - Upload sample JSON
   - AI scans structure
   - User selects columns and mappings

2. **Generate SQL script**
   ```javascript
   const sql = await generateSQL(config);
   // Show in modal for user to review/copy
   ```

3. **Save to warehouse**
   ```javascript
   await saveToWarehouse(config, connectionString);
   // Config ID returned: 5
   ```

4. **Run notebook**
   - Notebook reads from `config.json_loader_configs WHERE config_id = 5`
   - Processes data using saved mappings
   - Updates `last_run_status`, `last_run_date`, `last_row_count`

5. **Monitor execution**
   ```sql
   SELECT config_name, last_run_status, last_run_date, last_row_count
   FROM config.json_loader_configs
   WHERE config_name = 'SALES_DATA'
   ```

## Benefits Over JSON File Configs

| Aspect | JSON Files | Warehouse Tables |
|--------|------------|------------------|
| **Query** | Need to read file, parse JSON | Simple SQL queries |
| **Edit** | Edit file, re-upload | SQL UPDATE statement |
| **Version Control** | Git commits | Database triggers/audit tables |
| **Execution Tracking** | External logging | Built into table |
| **Access Control** | File permissions | Database permissions |
| **Automation** | File watchers | SQL triggers, stored procs |
| **Integration** | File parsing in code | Standard ODBC/JDBC |
