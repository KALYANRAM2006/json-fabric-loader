-- ============================================================================
-- Spark SQL Configuration: GENESYS_USERS (config_id = 5)
-- ============================================================================
-- Run this in a Fabric Lakehouse notebook connected to lk_Genesys

-- ⚠️ IMPORTANT: Check if config_id = 5 already exists
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_id = 5;
-- If exists_count > 0, config_id = 5 is already taken!

-- Check if config_name already exists
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_name = 'GENESYS_USERS';
-- If exists_count > 0, this config already exists!

-- ============================================================================
-- INSERT with config_id = 5 (Delta Lake compatible)
-- ============================================================================

-- Insert main configuration
INSERT INTO Config.json_loader_configs
SELECT
    5 as config_id,
    'GENESYS_USERS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/users*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_USERS' as target_table,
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
    5 as config_id,
    'USERID' as column_name,
    '$.id' as json_path,
    'STRING' as data_type,
    1 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    5 as config_id,
    'NAME' as column_name,
    '$.name' as json_path,
    'STRING' as data_type,
    2 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    5 as config_id,
    'EMAIL' as column_name,
    '$.email' as json_path,
    'STRING' as data_type,
    3 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    5 as config_id,
    'USERNAME' as column_name,
    '$.username' as json_path,
    'STRING' as data_type,
    4 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    5 as config_id,
    'DEPARTMENT' as column_name,
    '$.department' as json_path,
    'STRING' as data_type,
    5 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    5 as config_id,
    'DIVISIONID' as column_name,
    '$.division.id' as json_path,
    'STRING' as data_type,
    6 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    5 as config_id,
    'LOCATIONID' as column_name,
    '$.LOCATIONID' as json_path,
    'STRING' as data_type,
    7 as ordinal_position,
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
WHERE c.config_id = 5
GROUP BY c.config_name, c.config_id;
