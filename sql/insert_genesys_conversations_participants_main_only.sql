-- ============================================================================
-- Spark SQL Configuration: GENESYS_CONVERSATIONS_PARTICIPANTS (Main Config Only)
-- ============================================================================
-- Run this in a Fabric Lakehouse notebook

-- ⚠️ IMPORTANT: Check if configuration already exists before running
SELECT COUNT(*) as exists_count FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS';
-- If exists_count > 0, this config already exists!
-- Either DELETE the existing config first, or change the config_name to make it unique.

-- To delete existing config (if needed):
-- DELETE FROM Config.json_loader_column_mappings WHERE config_id = (SELECT config_id FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS');
-- DELETE FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS';

-- Check current max config_id (your new config will get max + 1)
SELECT COALESCE(MAX(config_id), 0) as current_max_config_id FROM Config.json_loader_configs;

-- ============================================================================
-- INSERT STATEMENT (config_id will be auto-generated as max + 1)
-- ============================================================================

-- Insert main configuration only
INSERT INTO Config.json_loader_configs (
    config_id, config_name, enabled,
    source_type, source_path, source_multiline, source_is_array,
    target_schema, target_table,
    load_mode, merge_keys,
    where_clause, custom_transforms,
    schedule_frequency,
    created_date, modified_date, created_by
)
VALUES (
    (SELECT COALESCE(MAX(config_id), 0) + 1 FROM Config.json_loader_configs),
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
    'WebUI'
);

-- Verification query
SELECT
    c.config_name,
    c.config_id,
    c.source_path,
    c.target_table,
    c.created_date
FROM Config.json_loader_configs c
WHERE c.config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS';

-- ============================================================================
-- NOTES:
-- ============================================================================
-- This INSERT only adds the main configuration record.
-- Column mappings should already exist in Config.json_loader_column_mappings
-- with the appropriate config_id linking to this configuration.
--
-- If you need to add column mappings later, use the config_id from the
-- verification query above.
