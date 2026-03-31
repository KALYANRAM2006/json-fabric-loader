# Universal JSON Loader V3 - Execution Logging Setup Guide

## Overview
This guide shows how to add comprehensive execution logging to your Universal JSON Loader V3 notebook. The log table tracks all processing runs with detailed metrics, timing, and error information.

---

## Step 1: Create the Log Table

### Run the CREATE TABLE Statement

Open your Fabric Lakehouse notebook and execute:

📄 **File**: [create_loader_execution_log_table.sql](../sql/create_loader_execution_log_table.sql)

```sql
CREATE TABLE IF NOT EXISTS Config.json_loader_execution_log (
    -- Primary identifiers
    log_id BIGINT,
    execution_id STRING,

    -- Configuration reference
    config_id BIGINT,
    config_name STRING,

    -- Execution timing
    execution_start_time TIMESTAMP,
    execution_end_time TIMESTAMP,
    duration_seconds DOUBLE,

    -- Status tracking
    status STRING,
    error_stage STRING,
    error_message STRING,
    error_traceback STRING,

    -- Source details
    source_path STRING,
    file_pattern STRING,
    files_processed INT,

    -- Target details
    target_schema STRING,
    target_table STRING,
    full_table_name STRING,
    load_mode STRING,
    merge_keys STRING,

    -- Data volume tracking
    rows_read BIGINT,
    rows_after_mapping BIGINT,
    rows_after_filter BIGINT,
    rows_loaded BIGINT,
    columns_mapped INT,

    -- Processing details
    where_clause STRING,
    dry_run BOOLEAN,
    load_all_mode BOOLEAN,

    -- Environment details
    notebook_name STRING,
    workspace_id STRING,
    lakehouse_id STRING,
    user_name STRING,
    spark_version STRING,

    -- Audit fields
    created_date TIMESTAMP,
    created_by STRING
)
USING DELTA
PARTITIONED BY (status)
COMMENT 'Execution log for Universal JSON Loader V3';
```

### Verify Table Creation

```sql
-- Check table structure
DESCRIBE EXTENDED Config.json_loader_execution_log;

-- Verify it's empty (or view existing logs)
SELECT COUNT(*) FROM Config.json_loader_execution_log;
```

---

## Step 2: Update Your V3 Notebook

### Replace Cell 6

Replace the entire **Cell 6** in your `Universal_JSON_Loader_V3_Warehouse_Config.ipynb` notebook with the code from:

📄 **File**: [Universal_JSON_Loader_V3_With_Execution_Logging.py](Universal_JSON_Loader_V3_With_Execution_Logging.py)

### What Changed?

1. **Execution ID Generation**
   ```python
   execution_id = str(uuid.uuid4())
   ```
   - Unique ID for each notebook run
   - Groups all configs processed together

2. **Environment Detection**
   ```python
   notebook_name = mssparkutils.runtime.context.get('notebookname', 'Unknown')
   workspace_id = spark.conf.get("spark.microsoft.fabric.workspace.id", "Unknown")
   lakehouse_id = spark.conf.get("spark.microsoft.fabric.lakehouse.id", "Unknown")
   user_name = spark.conf.get("spark.microsoft.fabric.user.name", "Unknown")
   ```

3. **Log Entry Function**
   ```python
   def log_execution(log_data):
       """Insert execution log entry into Config.json_loader_execution_log table"""
   ```

4. **Detailed Tracking**
   - Logs before and after each processing stage
   - Tracks row counts at each step
   - Captures full error messages and tracebacks
   - Records timing for performance analysis

---

## Step 3: Run and Verify

### Execute the Updated Notebook

1. Set your parameters in Cell 5:
   ```python
   load_all = True  # or False for single config
   dry_run = False  # or True to preview
   config_name = "GENESYS_QUEUE"  # if load_all = False
   ```

2. Run the notebook

3. Look for the Execution ID in output:
   ```
   🆔 Execution ID: 550e8400-e29b-41d4-a716-446655440000
   ```

### View Execution Logs

```sql
-- View logs from latest run
SELECT
    config_name,
    status,
    execution_start_time,
    duration_seconds,
    rows_loaded,
    error_message
FROM Config.json_loader_execution_log
ORDER BY execution_start_time DESC
LIMIT 20;
```

---

## Log Table Column Reference

### Primary Identifiers

| Column | Type | Description |
|--------|------|-------------|
| log_id | BIGINT | Auto-generated unique ID for each log entry |
| execution_id | STRING | UUID that groups all configs from single run |

### Configuration Reference

| Column | Type | Description |
|--------|------|-------------|
| config_id | BIGINT | Foreign key to json_loader_configs.config_id |
| config_name | STRING | Name of the configuration being processed |

### Execution Timing

| Column | Type | Description |
|--------|------|-------------|
| execution_start_time | TIMESTAMP | When this config started processing |
| execution_end_time | TIMESTAMP | When this config completed/failed |
| duration_seconds | DOUBLE | Total time taken in seconds |

### Status Tracking

| Column | Type | Description |
|--------|------|-------------|
| status | STRING | SUCCESS, FAILED, SKIPPED, DRY_RUN |
| error_stage | STRING | Reading JSON, Column Mapping, Filtering, Loading to Table, Unexpected |
| error_message | STRING | Full error message if failed |
| error_traceback | STRING | Python traceback for debugging |

### Source Details

| Column | Type | Description |
|--------|------|-------------|
| source_path | STRING | Path where JSON files were read from |
| file_pattern | STRING | File pattern used (e.g., *.json) |
| files_processed | INT | Number of files processed (future use) |

### Target Details

| Column | Type | Description |
|--------|------|-------------|
| target_schema | STRING | Target schema name |
| target_table | STRING | Target table name |
| full_table_name | STRING | Combined schema.table |
| load_mode | STRING | overwrite, append, merge, DRY_RUN |
| merge_keys | STRING | Merge keys if using merge mode |

### Data Volume Tracking

| Column | Type | Description |
|--------|------|-------------|
| rows_read | BIGINT | Number of rows read from JSON |
| rows_after_mapping | BIGINT | Number of rows after mapping (after array explosion) |
| rows_after_filter | BIGINT | Number of rows after applying where clause |
| rows_loaded | BIGINT | Number of rows actually loaded to target |
| columns_mapped | INT | Number of columns in the mapping |

### Processing Details

| Column | Type | Description |
|--------|------|-------------|
| where_clause | STRING | Filter applied (if any) |
| dry_run | BOOLEAN | Whether this was a dry run |
| load_all_mode | BOOLEAN | Whether processing all configs or single config |

### Environment Details

| Column | Type | Description |
|--------|------|-------------|
| notebook_name | STRING | Name of the notebook that ran this |
| workspace_id | STRING | Fabric workspace ID |
| lakehouse_id | STRING | Fabric lakehouse ID |
| user_name | STRING | User who executed the notebook |
| spark_version | STRING | Spark version used |

### Audit Fields

| Column | Type | Description |
|--------|------|-------------|
| created_date | TIMESTAMP | When this log entry was created |
| created_by | STRING | System/user that created the log entry |

---

## Common Query Patterns

### 1. View Latest Execution Summary

```sql
SELECT
    execution_id,
    config_name,
    status,
    execution_start_time,
    duration_seconds,
    rows_loaded,
    SUBSTRING(error_message, 1, 100) as error_summary
FROM Config.json_loader_execution_log
ORDER BY execution_start_time DESC
LIMIT 20;
```

### 2. View Full Details of Specific Execution

```sql
-- Replace with your execution_id from notebook output
SELECT
    config_name,
    status,
    execution_start_time,
    execution_end_time,
    duration_seconds,
    rows_read,
    rows_after_mapping,
    rows_after_filter,
    rows_loaded,
    full_table_name,
    load_mode,
    error_stage,
    error_message
FROM Config.json_loader_execution_log
WHERE execution_id = 'YOUR_EXECUTION_ID_HERE'
ORDER BY execution_start_time;
```

### 3. Execution Summary by Status

```sql
SELECT
    status,
    COUNT(*) as execution_count,
    ROUND(AVG(duration_seconds), 2) as avg_duration_sec,
    SUM(rows_loaded) as total_rows_loaded
FROM Config.json_loader_execution_log
GROUP BY status
ORDER BY execution_count DESC;
```

### 4. Failed Executions with Error Details

```sql
SELECT
    execution_start_time,
    config_name,
    error_stage,
    error_message,
    duration_seconds
FROM Config.json_loader_execution_log
WHERE status = 'FAILED'
ORDER BY execution_start_time DESC
LIMIT 10;
```

### 5. Performance by Config

```sql
SELECT
    config_name,
    COUNT(*) as run_count,
    ROUND(AVG(duration_seconds), 2) as avg_duration,
    ROUND(MIN(duration_seconds), 2) as min_duration,
    ROUND(MAX(duration_seconds), 2) as max_duration,
    SUM(rows_loaded) as total_rows_loaded
FROM Config.json_loader_execution_log
WHERE status = 'SUCCESS'
GROUP BY config_name
ORDER BY avg_duration DESC;
```

### 6. Today's Executions

```sql
SELECT
    execution_id,
    config_name,
    status,
    execution_start_time,
    duration_seconds,
    rows_loaded
FROM Config.json_loader_execution_log
WHERE DATE(execution_start_time) = CURRENT_DATE()
ORDER BY execution_start_time DESC;
```

### 7. Success Rate by Config

```sql
SELECT
    config_name,
    COUNT(*) as total_runs,
    SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) as success_count,
    SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) as failed_count,
    ROUND(
        SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        2
    ) as success_rate_pct
FROM Config.json_loader_execution_log
GROUP BY config_name
ORDER BY success_rate_pct DESC;
```

### 8. Recent Failed Executions with Full Traceback

```sql
SELECT
    execution_start_time,
    config_name,
    error_stage,
    error_message,
    error_traceback
FROM Config.json_loader_execution_log
WHERE status = 'FAILED'
ORDER BY execution_start_time DESC
LIMIT 5;
```

### 9. Data Volume Trend Over Time

```sql
SELECT
    DATE(execution_start_time) as execution_date,
    SUM(rows_loaded) as total_rows_loaded,
    COUNT(DISTINCT execution_id) as execution_count,
    AVG(duration_seconds) as avg_duration
FROM Config.json_loader_execution_log
WHERE status = 'SUCCESS'
GROUP BY DATE(execution_start_time)
ORDER BY execution_date DESC
LIMIT 30;
```

### 10. Slowest Configurations

```sql
SELECT
    config_name,
    full_table_name,
    execution_start_time,
    duration_seconds,
    rows_loaded,
    ROUND(rows_loaded / duration_seconds, 0) as rows_per_second
FROM Config.json_loader_execution_log
WHERE status = 'SUCCESS'
    AND rows_loaded > 0
ORDER BY duration_seconds DESC
LIMIT 10;
```

---

## Example Output

### During Execution

```
🆔 Execution ID: 550e8400-e29b-41d4-a716-446655440000
⏰ Started at: 2026-03-30 10:15:23
📓 Notebook: Universal_JSON_Loader_V3_Warehouse_Config
👤 User: john.doe@example.com
⚡ Spark: 3.4.1

================================================================================
🚀 Processing 1/12: GENESYS_QUEUE
================================================================================
✓ Read 150 records
✓ Mapped 3 columns
✓ Result: 150 rows (after array explosion)
💾 Loading to dbo.GENESYS_QUEUE (mode: append)
✅ Loaded 150 rows
⏱️  Completed in 5.23s

================================================================================
🚀 Processing 2/12: GENESYS_CONVERSATIONS
================================================================================
❌ Failed to read JSON source: Path does not exist: Files/Genesys/conversations/
⏭️  Skipping to next configuration...
```

### After Execution

```
================================================================================
📊 EXECUTION SUMMARY
================================================================================
🆔 Execution ID: 550e8400-e29b-41d4-a716-446655440000
✅ Successful: 11
❌ Failed:     1
⏭️  Skipped:    0
📋 Total:      12
================================================================================

📊 EXECUTION LOG (from database):
+-----------------------------+---------+-------------------+-----------+--------------+---------------+
|config_name                  |status   |target_table       |rows_loaded|duration_sec  |error_summary  |
+-----------------------------+---------+-------------------+-----------+--------------+---------------+
|GENESYS_QUEUE                |SUCCESS  |dbo.GENESYS_QUEUE  |150        |5.23          |null           |
|GENESYS_CONVERSATIONS        |FAILED   |null               |null       |0.12          |Path does not...|
|GENESYS_SKILLS               |SUCCESS  |dbo.GENESYS_SKILLS |250        |3.45          |null           |
+-----------------------------+---------+-------------------+-----------+--------------+---------------+

💡 To view complete execution details, run:
   SELECT * FROM Config.json_loader_execution_log WHERE execution_id = '550e8400-e29b-41d4-a716-446655440000'
```

---

## Benefits

### 1. Complete Audit Trail
- Every execution is logged with full details
- Track who ran what, when, and from where
- Compliance and troubleshooting support

### 2. Performance Monitoring
- Identify slow configurations
- Track data volume trends over time
- Optimize processing based on metrics

### 3. Error Analysis
- Full error messages and tracebacks
- Identify recurring issues
- Track which stage is failing most

### 4. Success Tracking
- Calculate success rates by config
- Monitor reliability over time
- Identify problematic configurations

### 5. Data Lineage
- Track how much data was loaded
- See transformation impact (rows read vs rows loaded)
- Verify data processing completeness

---

## Maintenance

### Regular Optimization

```sql
-- Run weekly or after large batch of inserts
OPTIMIZE Config.json_loader_execution_log;

-- Update statistics for better query performance
ANALYZE TABLE Config.json_loader_execution_log COMPUTE STATISTICS FOR ALL COLUMNS;
```

### Data Retention

```sql
-- Delete logs older than 90 days (adjust as needed)
DELETE FROM Config.json_loader_execution_log
WHERE execution_start_time < CURRENT_DATE() - INTERVAL 90 DAYS;

-- Vacuum to reclaim storage (run after DELETE)
VACUUM Config.json_loader_execution_log RETAIN 168 HOURS;
```

### Monitoring Dashboard Queries

Create a monitoring dashboard using these key metrics:

1. **Success Rate Last 24 Hours**
2. **Failed Executions Needing Attention**
3. **Top 10 Slowest Configurations**
4. **Data Volume Trend Last 30 Days**
5. **Error Frequency by Stage**

---

## Troubleshooting

### Issue: Log Table Not Found

**Error**: `Table or view not found: Config.json_loader_execution_log`

**Solution**: Run the CREATE TABLE statement from [create_loader_execution_log_table.sql](../sql/create_loader_execution_log_table.sql)

### Issue: Log Insert Fails

**Error**: `Failed to write to execution log: ...`

**Solution**: The main process continues even if logging fails. Check:
- Table permissions
- Schema name (Config vs config)
- Table exists in the lakehouse

### Issue: Execution ID Not Displayed

**Error**: Missing UUID in output

**Solution**: Ensure `import uuid` is at the top of Cell 6

### Issue: Environment Details Show "Unknown"

**Cause**: mssparkutils not available or permissions issue

**Solution**: This is non-critical - logging continues with "Unknown" values

---

## Best Practices

### 1. Always Create Log Table First
Before running the updated notebook, create the log table

### 2. Monitor Log Table Size
Set up retention policy based on your needs (30/60/90 days)

### 3. Optimize Regularly
Run OPTIMIZE weekly for better query performance

### 4. Use Execution ID for Troubleshooting
Always reference execution_id when investigating issues

### 5. Review Failed Executions Daily
Set up alerts or scheduled queries to review failures

### 6. Track Performance Trends
Monitor duration_seconds over time to catch degradation

---

## Files Reference

| File | Purpose |
|------|---------|
| [create_loader_execution_log_table.sql](../sql/create_loader_execution_log_table.sql) | CREATE TABLE statement |
| [Universal_JSON_Loader_V3_With_Execution_Logging.py](Universal_JSON_Loader_V3_With_Execution_Logging.py) | Updated Cell 6 code |
| [EXECUTION_LOGGING_SETUP_GUIDE.md](EXECUTION_LOGGING_SETUP_GUIDE.md) | This guide |

---

## Summary

✅ **Step 1**: Create log table using CREATE TABLE SQL
✅ **Step 2**: Replace Cell 6 in V3 notebook with logging version
✅ **Step 3**: Run notebook and verify logs are written
✅ **Step 4**: Use query patterns to monitor executions
✅ **Step 5**: Set up regular maintenance and monitoring

**Result**: Comprehensive execution tracking with full audit trail, performance metrics, and error details.

---

**Last Updated**: 2026-03-30
**Status**: Ready for Production ✅
