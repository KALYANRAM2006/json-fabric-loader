-- ============================================================================
-- Spark SQL Configuration: GENESYS_QUEUE (config_id = 3)
-- ============================================================================
-- Run this in a Fabric Lakehouse notebook connected to lk_Genesys

-- ⚠️ IMPORTANT: Check if config_id = 3 already exists
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_id = 3;
-- If exists_count > 0, config_id = 3 is already taken!

-- Check if config_name already exists
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_name = 'GENESYS_QUEUE';
-- If exists_count > 0, this config already exists!

-- ============================================================================
-- INSERT with config_id = 3 (Delta Lake compatible)
-- ============================================================================

-- Insert main configuration
INSERT INTO Config.json_loader_configs
SELECT
    3 as config_id,
    'GENESYS_QUEUE' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/conversations/*/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_QUEUE' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'manual' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'WebUI' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

-- Insert column mappings (mapping_id auto-generated, Delta Lake compatible)
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    3 as config_id,
    'ID' as column_name,
    '$.queue_id' as json_path,
    'STRING' as data_type,
    1 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    3 as config_id,
    'NAME' as column_name,
    '$.queue_name' as json_path,
    'STRING' as data_type,
    2 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    3 as config_id,
    'DIVISION_NAME' as column_name,
    '$.conversations[*].participants[*].sessions[*].metrics[*].name' as json_path,
    'STRING' as data_type,
    3 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Verification query
SELECT
    c.config_name,
    c.config_id,
    COUNT(cm.mapping_id) as column_count
FROM Config.json_loader_configs c
LEFT JOIN Config.json_loader_column_mappings cm ON c.config_id = cm.config_id
WHERE c.config_id = 3
GROUP BY c.config_name, c.config_id;
