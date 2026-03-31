-- ============================================================================
-- Spark SQL Configuration: GENESYS_CONVERSATIONS_PARTICIPANTS (Delta Table)
-- ============================================================================
-- Run this in a Fabric Lakehouse notebook connected to lk_Genesys
-- Delta Lake format requires special handling

-- ⚠️ IMPORTANT: Check if configuration already exists before running
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS';
-- If exists_count > 0, this config already exists!

-- To delete existing config (if needed):
-- DELETE FROM Config.json_loader_column_mappings
-- WHERE config_id = (SELECT config_id FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS');
-- DELETE FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS';

-- Check current max config_id (your new config will get max + 1)
SELECT COALESCE(MAX(config_id), 0) as current_max_config_id
FROM Config.json_loader_configs;

-- ============================================================================
-- STEP 1: Get the next config_id
-- ============================================================================
-- Run this first and note the next_config_id value
SELECT COALESCE(MAX(config_id), 0) + 1 as next_config_id
FROM Config.json_loader_configs;

-- ============================================================================
-- STEP 2: INSERT with the config_id from Step 1
-- ============================================================================
-- Replace <NEXT_CONFIG_ID> with the value from Step 1 (e.g., if Step 1 returned 6, use 6)

INSERT INTO Config.json_loader_configs
VALUES (
    <NEXT_CONFIG_ID>,  -- Replace with value from Step 1
    'GENESYS_CONVERSATIONS_PARTICIPANTS',
    1,
    'lakehouse',
    'Files/Genesys/conversations/*/*.json',
    1,
    0,
    'dbo',
    'GENESYS_CONVERSATIONS_PARTICIPANTS',
    'append',
    NULL,
    NULL,
    NULL,
    'manual',
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    'WebUI',
    NULL,  -- modified_by
    NULL,  -- last_run_date
    NULL,  -- last_run_status
    NULL,  -- last_run_message
    NULL   -- last_row_count
);

-- ============================================================================
-- STEP 3: Verification query
-- ============================================================================
SELECT
    config_name,
    config_id,
    source_path,
    target_table,
    created_date
FROM Config.json_loader_configs
WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS';

-- ============================================================================
-- ALTERNATIVE: Try this if the above doesn't work
-- ============================================================================
-- This version uses explicit column names (more compatible with Delta)
--
-- INSERT INTO Config.json_loader_configs (
--     config_id, config_name, enabled,
--     source_type, source_path, source_multiline, source_is_array,
--     target_schema, target_table,
--     load_mode, merge_keys,
--     where_clause, custom_transforms,
--     schedule_frequency,
--     created_date, modified_date, created_by,
--     modified_by, last_run_date, last_run_status, last_run_message, last_row_count
-- )
-- VALUES (
--     <NEXT_CONFIG_ID>,
--     'GENESYS_CONVERSATIONS_PARTICIPANTS',
--     1,
--     'lakehouse',
--     'Files/Genesys/conversations/*/*.json',
--     1,
--     0,
--     'dbo',
--     'GENESYS_CONVERSATIONS_PARTICIPANTS',
--     'append',
--     NULL,
--     NULL,
--     NULL,
--     'manual',
--     date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
--     date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
--     'WebUI',
--     NULL,
--     NULL,
--     NULL,
--     NULL,
--     NULL
-- );
