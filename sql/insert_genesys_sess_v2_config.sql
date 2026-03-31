-- ============================================================================
-- GENESYS_CONVERSATIONS_SESS_v2 Configuration
-- ============================================================================
-- This is a variant of GENESYS_CONVERSATIONS_SESS with queue_id field added
-- Based on Python ETL lines 661-672 where queue_id is added to sessions data
-- ============================================================================

-- Pre-Check: View Current Config IDs
SELECT config_id, config_name, target_table
FROM Config.json_loader_configs
WHERE config_name LIKE 'GENESYS%'
ORDER BY config_id;

-- Check what the next config_id will be
SELECT COALESCE(MAX(config_id), 0) + 1 as next_config_id
FROM Config.json_loader_configs;

-- ============================================================================
-- Main Configuration Record
-- ============================================================================
INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_CONVERSATIONS_SESS_v2' as config_name,
    1 as enabled,
    'Genesys conversation participant sessions with queue_id tracking' as description,
    'Files/Genesys/conversations/' as source_path,
    '*.json' as file_pattern,
    'json' as source_type,
    'dbo' as target_schema,
    'GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_v2_DLY' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    CAST(NULL AS TIMESTAMP) as last_run_date,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

-- ============================================================================
-- Column Mappings (14 columns - same as SESS plus queue_id)
-- ============================================================================

-- Column 1: ani
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'ani' as column_name,
    '$.conversations[*].participants[*].sessions[*].ani' as json_path,
    'STRING' as data_type,
    1 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 2: direction
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'direction' as column_name,
    '$.conversations[*].participants[*].sessions[*].direction' as json_path,
    'STRING' as data_type,
    2 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 3: dnis
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'dnis' as column_name,
    '$.conversations[*].participants[*].sessions[*].dnis' as json_path,
    'STRING' as data_type,
    3 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 4: edgeId
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'edgeId' as column_name,
    '$.conversations[*].participants[*].sessions[*].edgeId' as json_path,
    'STRING' as data_type,
    4 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 5: mediaType
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'mediaType' as column_name,
    '$.conversations[*].participants[*].sessions[*].mediaType' as json_path,
    'STRING' as data_type,
    5 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 6: protocolCallId
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'protocolCallId' as column_name,
    '$.conversations[*].participants[*].sessions[*].protocolCallId' as json_path,
    'STRING' as data_type,
    6 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 7: provider
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'provider' as column_name,
    '$.conversations[*].participants[*].sessions[*].provider' as json_path,
    'STRING' as data_type,
    7 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 8: recording
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'recording' as column_name,
    '$.conversations[*].participants[*].sessions[*].recording' as json_path,
    'BOOLEAN' as data_type,
    8 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 9: sessionDnis
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'sessionDnis' as column_name,
    '$.conversations[*].participants[*].sessions[*].sessionDnis' as json_path,
    'STRING' as data_type,
    9 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 10: sessionId
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'sessionId' as column_name,
    '$.conversations[*].participants[*].sessions[*].sessionId' as json_path,
    'STRING' as data_type,
    10 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 11: participantId
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'participantId' as column_name,
    '$.conversations[*].participants[*].participantId' as json_path,
    'STRING' as data_type,
    11 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 12: conversationId
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'conversationId' as column_name,
    '$.conversations[*].conversationId' as json_path,
    'STRING' as data_type,
    12 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 13: activeSkillIds
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'activeSkillIds' as column_name,
    '$.conversations[*].participants[*].sessions[*].activeSkillIds' as json_path,
    'ARRAY<STRING>' as data_type,
    13 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- Column 14: queue_id (NEW - Added in v2)
INSERT INTO Config.json_loader_column_mappings
SELECT
    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,
    (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2') as config_id,
    'queue_id' as column_name,
    '$.queue_id' as json_path,
    'STRING' as data_type,
    14 as ordinal_position,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date
FROM Config.json_loader_column_mappings
LIMIT 1;

-- ============================================================================
-- Verification Queries
-- ============================================================================

-- Verify the configuration was inserted
SELECT config_id, config_name, target_table, enabled
FROM Config.json_loader_configs
WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2';

-- Verify all column mappings were inserted
SELECT
    mapping_id,
    column_name,
    json_path,
    data_type,
    ordinal_position
FROM Config.json_loader_column_mappings
WHERE config_id = (SELECT config_id FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2')
ORDER BY ordinal_position;

-- Count mappings (should be 14)
SELECT COUNT(*) as mapping_count
FROM Config.json_loader_column_mappings
WHERE config_id = (SELECT config_id FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_v2');

-- ============================================================================
-- NOTES
-- ============================================================================
-- 1. This v2 variant assumes queue_id is present in the source JSON at root level
--    If queue_id needs to be added during processing (like Python ETL does),
--    you may need to organize JSON files by queue or use a different approach
--
-- 2. Python ETL added queue_id via: sessions_v2_df['queue_id'] = queue_id
--    This was done within a loop processing each queue separately
--
-- 3. Alternative approaches for queue_id tracking:
--    - Option A: Store files in queue-specific folders (Files/Genesys/conversations/{queue_id}/*.json)
--    - Option B: Ensure source API includes queue_id in the JSON output
--    - Option C: Add queue_id as a custom transformation in the loader
-- ============================================================================
