-- ============================================================================
-- Spark SQL Configuration: Genesys_Conversations (config_id = 2)
-- ============================================================================
-- Run this in a Fabric Lakehouse notebook connected to lk_Genesys

-- ⚠️ IMPORTANT: Check if config_id = 2 already exists
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_id = 2;
-- If exists_count > 0, config_id = 2 is already taken!

-- Check if config_name already exists
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_name = 'Genesys_Conversations';
-- If exists_count > 0, this config already exists!

-- ============================================================================
-- INSERT with config_id = 2 (Delta Lake compatible)
-- ============================================================================

-- Insert main configuration
INSERT INTO Config.json_loader_configs
SELECT
    2 as config_id,
    'Genesys_Conversations' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/conversations/*/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'Genesys_Conversations' as target_table,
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
    2 as config_id,
    'conversationEnd' as column_name,
    '$.conversations[*].conversationEnd' as json_path,
    'TIMESTAMP' as data_type,
    1 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    2 as config_id,
    'conversationId' as column_name,
    '$.conversations[*].conversationId' as json_path,
    'STRING' as data_type,
    2 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    2 as config_id,
    'conversationStart' as column_name,
    '$.conversations[*].conversationStart' as json_path,
    'TIMESTAMP' as data_type,
    3 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    2 as config_id,
    'divisionIds' as column_name,
    '$.conversations[*].divisionIds' as json_path,
    'ARRAY<STRING>' as data_type,
    4 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    2 as config_id,
    'mediaStatsMinConversationMos' as column_name,
    '$.conversations[*].mediaStatsMinConversationMos' as json_path,
    'DOUBLE' as data_type,
    5 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    2 as config_id,
    'mediaStatsMinConversationRFactor' as column_name,
    '$.conversations[*].mediaStatsMinConversationRFactor' as json_path,
    'DOUBLE' as data_type,
    6 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    2 as config_id,
    'originatingDirection' as column_name,
    '$.conversations[*].originatingDirection' as json_path,
    'STRING' as data_type,
    7 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    2 as config_id,
    'conferenceStart' as column_name,
    '$.conversations[*].conferenceStart' as json_path,
    'TIMESTAMP' as data_type,
    8 as ordinal_position,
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
WHERE c.config_id = 2
GROUP BY c.config_name, c.config_id;
