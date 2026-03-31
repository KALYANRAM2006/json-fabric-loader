-- ============================================================================
-- Complete Genesys ETL Configuration - All Configs with Auto-Generated IDs
-- ============================================================================
-- This file replaces the Python ETL process (genesys_dly_etl.py)
-- Run this entire file in your lk_Genesys Fabric Lakehouse notebook
-- Config IDs are auto-generated to avoid conflicts with existing configs

-- ============================================================================
-- Pre-Check: View Current Config IDs
-- ============================================================================
SELECT config_id, config_name, target_table
FROM Config.json_loader_configs
ORDER BY config_id;

-- Check what the next config_id will be
SELECT COALESCE(MAX(config_id), 0) + 1 as next_config_id
FROM Config.json_loader_configs;

-- ============================================================================
-- 1. GENESYS_QUEUE
-- ============================================================================
-- Source: https://api.usw2.pure.cloud/api/v2/routing/queues?pageSize=200
-- Old Python: GENESYS_QUEUE_DLY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_QUEUE' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/queues/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_QUEUE' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_QUEUE') as config_id, 'ID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_QUEUE') as config_id, 'NAME' as column_name, '$.entities[*].name' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_QUEUE') as config_id, 'DIVISION_NAME' as column_name, '$.entities[*].division.name' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 2. GENESYS_SKILLS
-- ============================================================================
-- Source: https://api.usw2.pure.cloud/api/v2/routing/skills?pageSize=200
-- Old Python: GENESYS_SKILLS_DAILY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_SKILLS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/skills/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_SKILLS' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_SKILLS') as config_id, 'ID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_SKILLS') as config_id, 'NAME' as column_name, '$.entities[*].name' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_SKILLS') as config_id, 'STATE' as column_name, '$.entities[*].state' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_SKILLS') as config_id, 'VERSION' as column_name, '$.entities[*].version' as json_path, 'INT' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_SKILLS') as config_id, 'SELFURI' as column_name, '$.entities[*].selfUri' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 3. GENESYS_USERS
-- ============================================================================
-- Source: https://api.usw2.pure.cloud/api/v2/users?pageSize=500
-- Old Python: GENESYS_USERS_DLY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_USERS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/users/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_USERS' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USERS') as config_id, 'USERID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USERS') as config_id, 'NAME' as column_name, '$.entities[*].name' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USERS') as config_id, 'EMAIL' as column_name, '$.entities[*].email' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USERS') as config_id, 'USERNAME' as column_name, '$.entities[*].username' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USERS') as config_id, 'DEPARTMENT' as column_name, '$.entities[*].department' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USERS') as config_id, 'DIVISIONID' as column_name, '$.entities[*].division.id' as json_path, 'STRING' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USERS') as config_id, 'LOCATIONID' as column_name, '$.entities[*].location.id' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 4. GENESYS_WRAPUP_CODES
-- ============================================================================
-- Source: https://api.usw2.pure.cloud/api/v2/routing/wrapupcodes?pageSize=250
-- Old Python: GENESYS_WRAPUP_CODES

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_WRAPUP_CODES' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/wrapupcodes/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_WRAPUP_CODES' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'WRAPUPCODEID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'NAME' as column_name, '$.entities[*].name' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'DIVISIONID' as column_name, '$.entities[*].division.id' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'DESCRIPTION' as column_name, '$.entities[*].description' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'DATECREATED' as column_name, '$.entities[*].dateCreated' as json_path, 'TIMESTAMP' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'DATEMODIFIED' as column_name, '$.entities[*].dateModified' as json_path, 'TIMESTAMP' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'CREATEDBY' as column_name, '$.entities[*].createdBy' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'MODIFIEDBY' as column_name, '$.entities[*].modifiedBy' as json_path, 'STRING' as data_type, 8 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES') as config_id, 'SELFURI' as column_name, '$.entities[*].selfUri' as json_path, 'STRING' as data_type, 9 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 5. GENESYS_WRAPUP_CODES_DIVISION
-- ============================================================================
-- Division information from wrapup codes
-- Old Python: GENESYS_WRAPUP_CODES_DIVISION

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_WRAPUP_CODES_DIVISION' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/wrapupcodes/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_WRAPUP_CODES_DIVISION' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES_DIVISION') as config_id, 'WRAPUPCODEID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES_DIVISION') as config_id, 'DIVISIONID' as column_name, '$.entities[*].division.id' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_WRAPUP_CODES_DIVISION') as config_id, 'DIVISIONNAME' as column_name, '$.entities[*].division.name' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 6. GENESYS_CONVERSATIONS
-- ============================================================================
-- Main conversation data
-- Old Python: GENESYS_CONVERSATIONS_DLY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_CONVERSATIONS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/conversations/*/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_CONVERSATIONS' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS') as config_id, 'conversationEnd' as column_name, '$.conversations[*].conversationEnd' as json_path, 'TIMESTAMP' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS') as config_id, 'conversationId' as column_name, '$.conversations[*].conversationId' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS') as config_id, 'conversationStart' as column_name, '$.conversations[*].conversationStart' as json_path, 'TIMESTAMP' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS') as config_id, 'divisionIds' as column_name, '$.conversations[*].divisionIds' as json_path, 'ARRAY<STRING>' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS') as config_id, 'mediaStatsMinConversationMos' as column_name, '$.conversations[*].mediaStatsMinConversationMos' as json_path, 'DOUBLE' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS') as config_id, 'mediaStatsMinConversationRFactor' as column_name, '$.conversations[*].mediaStatsMinConversationRFactor' as json_path, 'DOUBLE' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS') as config_id, 'originatingDirection' as column_name, '$.conversations[*].originatingDirection' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS') as config_id, 'conferenceStart' as column_name, '$.conversations[*].conferenceStart' as json_path, 'TIMESTAMP' as data_type, 8 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 7. GENESYS_CONVERSATIONS_PARTICIPANTS
-- ============================================================================
-- Participant information
-- Old Python: GENESYS_CONVERSATIONS_PARTICIPANTS_DLY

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
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS') as config_id, 'externalContactId' as column_name, '$.conversations[*].participants[*].externalContactId' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS') as config_id, 'participantId' as column_name, '$.conversations[*].participants[*].participantId' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS') as config_id, 'participantName' as column_name, '$.conversations[*].participants[*].participantName' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS') as config_id, 'purpose' as column_name, '$.conversations[*].participants[*].purpose' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS') as config_id, 'conversationId' as column_name, '$.conversations[*].conversationId' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS') as config_id, 'userId' as column_name, '$.conversations[*].participants[*].userId' as json_path, 'STRING' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 8. GENESYS_CONVERSATIONS_SESS
-- ============================================================================
-- Session information
-- Old Python: GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_CONVERSATIONS_SESS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/conversations/*/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_CONVERSATIONS_SESS' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'ani' as column_name, '$.conversations[*].participants[*].sessions[*].ani' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'direction' as column_name, '$.conversations[*].participants[*].sessions[*].direction' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'dnis' as column_name, '$.conversations[*].participants[*].sessions[*].dnis' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'edgeId' as column_name, '$.conversations[*].participants[*].sessions[*].edgeId' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'mediaType' as column_name, '$.conversations[*].participants[*].sessions[*].mediaType' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'protocolCallId' as column_name, '$.conversations[*].participants[*].sessions[*].protocolCallId' as json_path, 'STRING' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'provider' as column_name, '$.conversations[*].participants[*].sessions[*].provider' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'recording' as column_name, '$.conversations[*].participants[*].sessions[*].recording' as json_path, 'BOOLEAN' as data_type, 8 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'sessionDnis' as column_name, '$.conversations[*].participants[*].sessions[*].sessionDnis' as json_path, 'STRING' as data_type, 9 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'sessionId' as column_name, '$.conversations[*].participants[*].sessions[*].sessionId' as json_path, 'STRING' as data_type, 10 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'participantId' as column_name, '$.conversations[*].participants[*].participantId' as json_path, 'STRING' as data_type, 11 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'conversationId' as column_name, '$.conversations[*].conversationId' as json_path, 'STRING' as data_type, 12 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS') as config_id, 'activeSkillIds' as column_name, '$.conversations[*].participants[*].sessions[*].activeSkillIds' as json_path, 'ARRAY<STRING>' as data_type, 13 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 9. GENESYS_CONVERSATIONS_SESS_METRICS
-- ============================================================================
-- Metrics from sessions
-- Old Python: GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_CONVERSATIONS_SESS_METRICS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/conversations/*/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_CONVERSATIONS_SESS_METRICS' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_METRICS') as config_id, 'conversationId' as column_name, '$.conversations[*].conversationId' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_METRICS') as config_id, 'participantId' as column_name, '$.conversations[*].participants[*].participantId' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_METRICS') as config_id, 'sessionId' as column_name, '$.conversations[*].participants[*].sessions[*].sessionId' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_METRICS') as config_id, 'name' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].name' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_METRICS') as config_id, 'value' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].value' as json_path, 'DOUBLE' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_METRICS') as config_id, 'emitDate' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].emitDate' as json_path, 'TIMESTAMP' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 10. GENESYS_CONVERSATIONS_SESS_SEGMENTS
-- ============================================================================
-- Segments from sessions
-- Old Python: GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_CONVERSATIONS_SESS_SEGMENTS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/conversations/*/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_CONVERSATIONS_SESS_SEGMENTS' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'conference' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].conference' as json_path, 'BOOLEAN' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'segmentEnd' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentEnd' as json_path, 'TIMESTAMP' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'segmentStart' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentStart' as json_path, 'TIMESTAMP' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'segmentType' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentType' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'sessionId' as column_name, '$.conversations[*].participants[*].sessions[*].sessionId' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'participantId' as column_name, '$.conversations[*].participants[*].participantId' as json_path, 'STRING' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'conversationId' as column_name, '$.conversations[*].conversationId' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'disconnectType' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].disconnectType' as json_path, 'STRING' as data_type, 8 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'queueId' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].queueId' as json_path, 'STRING' as data_type, 9 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'wrapUpCode' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].wrapUpCode' as json_path, 'STRING' as data_type, 10 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_CONVERSATIONS_SESS_SEGMENTS') as config_id, 'errorCode' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].errorCode' as json_path, 'STRING' as data_type, 11 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 11. GENESYS_USER_PRESENCE
-- ============================================================================
-- User presence data
-- Old Python: GENESYS_USER_PRESENCE_DLY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_USER_PRESENCE' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/user_details/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_USER_PRESENCE' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_PRESENCE') as config_id, 'userId' as column_name, '$.userDetails[*].userId' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_PRESENCE') as config_id, 'startTime' as column_name, '$.userDetails[*].primaryPresence[*].startTime' as json_path, 'TIMESTAMP' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_PRESENCE') as config_id, 'endTime' as column_name, '$.userDetails[*].primaryPresence[*].endTime' as json_path, 'TIMESTAMP' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_PRESENCE') as config_id, 'systemPresence' as column_name, '$.userDetails[*].primaryPresence[*].systemPresence' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_PRESENCE') as config_id, 'organizationPresenceId' as column_name, '$.userDetails[*].primaryPresence[*].organizationPresenceId' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 12. GENESYS_USER_ROUTING
-- ============================================================================
-- User routing status data
-- Old Python: GENESYS_USER_ROUTING_DLY

INSERT INTO Config.json_loader_configs
SELECT
    COALESCE(MAX(config_id), 0) + 1 as config_id,
    'GENESYS_USER_ROUTING' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/user_details/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_USER_ROUTING' as target_table,
    'append' as load_mode,
    NULL as merge_keys,
    NULL as where_clause,
    NULL as custom_transforms,
    'daily' as schedule_frequency,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,
    'Migration' as created_by,
    NULL as modified_by,
    NULL as last_run_date,
    NULL as last_run_status,
    NULL as last_run_message,
    CAST(NULL AS BIGINT) as last_row_count
FROM Config.json_loader_configs
LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_ROUTING') as config_id, 'userId' as column_name, '$.userDetails[*].userId' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_ROUTING') as config_id, 'startTime' as column_name, '$.userDetails[*].routingStatus[*].startTime' as json_path, 'TIMESTAMP' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_ROUTING') as config_id, 'endTime' as column_name, '$.userDetails[*].routingStatus[*].endTime' as json_path, 'TIMESTAMP' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, (SELECT MAX(config_id) FROM Config.json_loader_configs WHERE config_name = 'GENESYS_USER_ROUTING') as config_id, 'routingStatus' as column_name, '$.userDetails[*].routingStatus[*].routingStatus' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- Final Verification Query - Show All Inserted Configs
-- ============================================================================
SELECT
    c.config_id,
    c.config_name,
    c.source_path,
    c.target_table,
    COUNT(cm.mapping_id) as column_count,
    c.enabled,
    c.schedule_frequency,
    c.created_date
FROM Config.json_loader_configs c
LEFT JOIN Config.json_loader_column_mappings cm ON c.config_id = cm.config_id
WHERE c.config_name LIKE 'GENESYS%'
GROUP BY c.config_id, c.config_name, c.source_path, c.target_table, c.enabled, c.schedule_frequency, c.created_date
ORDER BY c.config_id;
