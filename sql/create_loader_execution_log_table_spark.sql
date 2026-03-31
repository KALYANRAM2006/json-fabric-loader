-- ============================================================================
-- Universal JSON Loader V3 - Execution Log Table (Spark SQL Compatible)
-- ============================================================================
-- This table stores comprehensive execution logs for all config processing runs
-- Including success/failure status, timing, row counts, and error details
-- ============================================================================

-- Drop table if exists (use with caution in production)
-- DROP TABLE IF EXISTS Config.json_loader_execution_log;

-- Create the execution log table (NO INLINE COMMENTS - Spark SQL compatible)
CREATE TABLE IF NOT EXISTS Config.json_loader_execution_log (
    log_id BIGINT,
    execution_id STRING,
    config_id BIGINT,
    config_name STRING,
    execution_start_time TIMESTAMP,
    execution_end_time TIMESTAMP,
    duration_seconds DOUBLE,
    status STRING,
    error_stage STRING,
    error_message STRING,
    error_traceback STRING,
    source_path STRING,
    file_pattern STRING,
    files_processed INT,
    target_schema STRING,
    target_table STRING,
    full_table_name STRING,
    load_mode STRING,
    merge_keys STRING,
    rows_read BIGINT,
    rows_after_mapping BIGINT,
    rows_after_filter BIGINT,
    rows_loaded BIGINT,
    columns_mapped INT,
    where_clause STRING,
    dry_run BOOLEAN,
    load_all_mode BOOLEAN,
    notebook_name STRING,
    workspace_id STRING,
    lakehouse_id STRING,
    user_name STRING,
    spark_version STRING,
    created_date TIMESTAMP,
    created_by STRING
)
USING DELTA
PARTITIONED BY (status)
COMMENT 'Execution log for Universal JSON Loader V3 - tracks all config processing runs';

-- ============================================================================
-- Verification
-- ============================================================================

-- Verify table was created
DESCRIBE EXTENDED Config.json_loader_execution_log;

-- Check table is empty
SELECT COUNT(*) as row_count FROM Config.json_loader_execution_log;

-- ============================================================================
-- Column Reference
-- ============================================================================
-- log_id: Auto-generated unique ID for each log entry
-- execution_id: UUID to group all configs from single notebook run
-- config_id: FK to json_loader_configs.config_id
-- config_name: Name of the configuration being processed
-- execution_start_time: When this config started processing
-- execution_end_time: When this config completed/failed
-- duration_seconds: Total time taken in seconds
-- status: SUCCESS, FAILED, SKIPPED, DRY_RUN
-- error_stage: Reading JSON, Column Mapping, Filtering, Loading to Table, Unexpected
-- error_message: Full error message if failed
-- error_traceback: Python traceback for debugging
-- source_path: Path where JSON files were read from
-- file_pattern: File pattern used (e.g., *.json)
-- files_processed: Number of files processed
-- target_schema: Target schema name
-- target_table: Target table name
-- full_table_name: Combined schema.table
-- load_mode: overwrite, append, merge, DRY_RUN
-- merge_keys: Merge keys if using merge mode
-- rows_read: Number of rows read from JSON
-- rows_after_mapping: Number of rows after mapping (after array explosion)
-- rows_after_filter: Number of rows after applying where clause
-- rows_loaded: Number of rows actually loaded to target
-- columns_mapped: Number of columns in the mapping
-- where_clause: Filter applied (if any)
-- dry_run: Whether this was a dry run
-- load_all_mode: Whether processing all configs or single config
-- notebook_name: Name of the notebook that ran this
-- workspace_id: Fabric workspace ID
-- lakehouse_id: Fabric lakehouse ID
-- user_name: User who executed the notebook
-- spark_version: Spark version used
-- created_date: When this log entry was created
-- created_by: System/user that created the log entry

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
    ROUND(AVG(duration_seconds), 2) as avg_duration,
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
    ROUND(AVG(duration_seconds), 2) as avg_duration,
    ROUND(MIN(duration_seconds), 2) as min_duration,
    ROUND(MAX(duration_seconds), 2) as max_duration,
    SUM(rows_loaded) as total_rows_loaded
FROM Config.json_loader_execution_log
WHERE status = 'SUCCESS'
GROUP BY config_name
ORDER BY avg_duration DESC;

-- View execution history for specific execution_id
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

-- Success rate by config
SELECT
    config_name,
    COUNT(*) as total_runs,
    SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) as success_count,
    SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) as failed_count,
    ROUND(SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as success_rate_pct
FROM Config.json_loader_execution_log
GROUP BY config_name
ORDER BY success_rate_pct DESC;

-- Data volume trend over time
SELECT
    DATE(execution_start_time) as execution_date,
    SUM(rows_loaded) as total_rows_loaded,
    COUNT(DISTINCT execution_id) as execution_count,
    ROUND(AVG(duration_seconds), 2) as avg_duration
FROM Config.json_loader_execution_log
WHERE status = 'SUCCESS'
GROUP BY DATE(execution_start_time)
ORDER BY execution_date DESC
LIMIT 30;

-- Slowest configurations
SELECT
    config_name,
    full_table_name,
    execution_start_time,
    duration_seconds,
    rows_loaded,
    ROUND(rows_loaded / NULLIF(duration_seconds, 0), 0) as rows_per_second
FROM Config.json_loader_execution_log
WHERE status = 'SUCCESS'
    AND rows_loaded > 0
ORDER BY duration_seconds DESC
LIMIT 10;

-- ============================================================================
-- Performance Optimization (Run periodically)
-- ============================================================================

-- Optimize table for better query performance
-- OPTIMIZE Config.json_loader_execution_log;

-- Update statistics
-- ANALYZE TABLE Config.json_loader_execution_log COMPUTE STATISTICS FOR ALL COLUMNS;

-- ============================================================================
-- Data Retention (Optional - adjust retention period as needed)
-- ============================================================================

-- Delete logs older than 90 days
-- DELETE FROM Config.json_loader_execution_log
-- WHERE execution_start_time < DATE_SUB(CURRENT_DATE(), 90);

-- Vacuum to reclaim storage (run after DELETE)
-- VACUUM Config.json_loader_execution_log RETAIN 168 HOURS;
