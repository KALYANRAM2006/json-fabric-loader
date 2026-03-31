-- ============================================================================
-- Spark SQL Configuration: GENESYS_CONVERSATIONS_PARTICIPANTS (Auto ID)
-- ============================================================================
-- Run this in a Fabric Lakehouse notebook connected to lk_Genesys
-- Uses INSERT INTO ... SELECT to auto-generate config_id

-- ⚠️ IMPORTANT: Check if configuration already exists before running
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS';
-- If exists_count > 0, this config already exists!

-- Check current max config_id (your new config will get max + 1)
SELECT COALESCE(MAX(config_id), 0) as current_max_config_id
FROM Config.json_loader_configs;

-- ============================================================================
-- INSERT with auto-generated config_id using SELECT
-- ============================================================================

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_CONVERSATIONS_PARTICIPANTS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/conversations/*/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_CONVERSATIONS_PARTICIPANTS' as target_table,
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

-- ============================================================================
-- Verification query
-- ============================================================================
SELECT
    config_name,
    config_id,
    source_path,
    target_table,
    created_date
FROM Config.json_loader_configs
WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS';
