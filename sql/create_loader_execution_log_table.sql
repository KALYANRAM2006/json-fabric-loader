-- ============================================================================
-- Universal JSON Loader V3 - Execution Log Table
-- ============================================================================
-- This table stores comprehensive execution logs for all config processing runs
-- Including success/failure status, timing, row counts, and error details
-- ============================================================================

-- Drop table if exists (use with caution in production)
-- DROP TABLE IF EXISTS Config.json_loader_execution_log;

-- Create the execution log table
CREATE TABLE IF NOT EXISTS Config.json_loader_execution_log (
    -- Primary identifiers
    log_id BIGINT,  -- Auto-generated unique ID for each log entry
    execution_id STRING,  -- UUID to group all configs from single notebook run

    -- Configuration reference
    config_id BIGINT,  -- FK to json_loader_configs.config_id
    config_name STRING,  -- Name of the configuration being processed

    -- Execution timing
    execution_start_time TIMESTAMP,  -- When this config started processing
    execution_end_time TIMESTAMP,  -- When this config completed/failed
    duration_seconds DOUBLE,  -- Total time taken in seconds

    -- Status tracking
    status STRING,  -- SUCCESS, FAILED, SKIPPED, DRY_RUN
    error_stage STRING,  -- Reading JSON, Column Mapping, Filtering, Loading to Table, Unexpected
    error_message STRING,  -- Full error message if failed
    error_traceback STRING,  -- Python traceback for debugging

    -- Source details
    source_path STRING,  -- Path where JSON files were read from
    file_pattern STRING,  -- File pattern used (e.g., *.json)
    files_processed INT,  -- Number of files processed

    -- Target details
    target_schema STRING,  -- Target schema name
    target_table STRING,  -- Target table name
    full_table_name STRING,  -- Combined schema.table
    load_mode STRING,  -- overwrite, append, merge, DRY_RUN
    merge_keys STRING,  -- Merge keys if using merge mode

    -- Data volume tracking
    rows_read BIGINT,  -- Number of rows read from JSON
    rows_after_mapping BIGINT,  -- Number of rows after mapping (after array explosion)
    rows_after_filter BIGINT,  -- Number of rows after applying where clause
    rows_loaded BIGINT,  -- Number of rows actually loaded to target
    columns_mapped INT,  -- Number of columns in the mapping

    -- Processing details
    where_clause STRING,  -- Filter applied (if any)
    dry_run BOOLEAN,  -- Whether this was a dry run
    load_all_mode BOOLEAN,  -- Whether processing all configs or single config

    -- Environment details
    notebook_name STRING,  -- Name of the notebook that ran this
    workspace_id STRING,  -- Fabric workspace ID
    lakehouse_id STRING,  -- Fabric lakehouse ID
    user_name STRING,  -- User who executed the notebook
    spark_version STRING,  -- Spark version used

    -- Audit fields
    created_date TIMESTAMP,  -- When this log entry was created
    created_by STRING  -- System/user that created the log entry
)
USING DELTA
PARTITIONED BY (status)
COMMENT 'Execution log for Universal JSON Loader V3 - tracks all config processing runs';

-- ============================================================================
-- Create indexes for faster querying
-- ============================================================================

-- Note: Delta tables use statistics and data skipping instead of traditional indexes
-- Optimize the table for common query patterns
OPTIMIZE Config.json_loader_execution_log;

-- Collect statistics for better query performance
ANALYZE TABLE Config.json_loader_execution_log COMPUTE STATISTICS FOR ALL COLUMNS;

-- ============================================================================
-- Verification
-- ============================================================================

-- Verify table was created
DESCRIBE EXTENDED Config.json_loader_execution_log;

-- Check table properties
SHOW CREATE TABLE Config.json_loader_execution_log;

-- ============================================================================
-- Common Query Patterns
-- ============================================================================

-- View recent executions
SELECT
    execution_id,
    config_name,
    status,
    execution_start_time,
    duration_seconds,
    rows_loaded,
    error_message
FROM Config.json_loader_execution_log
ORDER BY execution_start_time DESC
LIMIT 20;

-- View execution summary by status
SELECT
    status,
    COUNT(*) as execution_count,
    AVG(duration_seconds) as avg_duration,
    SUM(rows_loaded) as total_rows_loaded
FROM Config.json_loader_execution_log
GROUP BY status
ORDER BY execution_count DESC;

-- View failed executions with error details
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

-- View performance by config
SELECT
    config_name,
    COUNT(*) as run_count,
    AVG(duration_seconds) as avg_duration,
    MIN(duration_seconds) as min_duration,
    MAX(duration_seconds) as max_duration,
    SUM(rows_loaded) as total_rows_loaded
FROM Config.json_loader_execution_log
WHERE status = 'SUCCESS'
GROUP BY config_name
ORDER BY avg_duration DESC;

-- View execution history for specific execution_id (full run details)
SELECT
    config_name,
    status,
    duration_seconds,
    rows_read,
    rows_loaded,
    error_stage,
    error_message
FROM Config.json_loader_execution_log
WHERE execution_id = 'YOUR_EXECUTION_ID_HERE'
ORDER BY execution_start_time;

-- View today's executions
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

-- ============================================================================
-- Cleanup Queries (Optional - use with caution)
-- ============================================================================

-- Delete logs older than 90 days
-- DELETE FROM Config.json_loader_execution_log
-- WHERE execution_start_time < CURRENT_DATE() - INTERVAL 90 DAYS;

-- Vacuum to remove deleted files (run after DELETE)
-- VACUUM Config.json_loader_execution_log RETAIN 168 HOURS;

-- ============================================================================
-- Performance Optimization
-- ============================================================================

-- Regularly optimize the table to improve query performance
-- Run this weekly or after large batch of inserts
-- OPTIMIZE Config.json_loader_execution_log;

-- Update statistics after significant data changes
-- ANALYZE TABLE Config.json_loader_execution_log COMPUTE STATISTICS FOR ALL COLUMNS;

-- ============================================================================
-- NOTES
-- ============================================================================
-- 1. log_id is generated as COALESCE(MAX(log_id), 0) + 1 in INSERT statements
-- 2. execution_id is generated once per notebook run using uuid.uuid4()
-- 3. Partition by status helps with query performance when filtering by status
-- 4. Delta Lake automatically handles updates and deletes with ACID guarantees
-- 5. Consider retention policy based on your compliance requirements
-- ============================================================================
