-- ============================================================================
-- Complete Genesys ETL Configuration for Universal JSON Loader
-- ============================================================================
-- This replaces the Python ETL process (genesys_dly_etl.py) with config-driven loading
-- Run these in sequence in your lk_Genesys Fabric Lakehouse notebook

-- ============================================================================
-- 1. GENESYS_QUEUE (config_id = 6)
-- ============================================================================
-- Source: https://api.usw2.pure.cloud/api/v2/routing/queues?pageSize=200
-- Old Python: qdf[['id','name','division.name']]

INSERT INTO Config.json_loader_configs
SELECT
    6 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 6 as config_id, 'ID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 6 as config_id, 'NAME' as column_name, '$.entities[*].name' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 6 as config_id, 'DIVISION_NAME' as column_name, '$.entities[*].division.name' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 2. GENESYS_SKILLS (config_id = 7)
-- ============================================================================
-- Source: https://api.usw2.pure.cloud/api/v2/routing/skills?pageSize=200
-- Old Python: skills_df from skills['entities']

INSERT INTO Config.json_loader_configs
SELECT
    7 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 7 as config_id, 'ID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 7 as config_id, 'NAME' as column_name, '$.entities[*].name' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 7 as config_id, 'STATE' as column_name, '$.entities[*].state' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 7 as config_id, 'VERSION' as column_name, '$.entities[*].version' as json_path, 'INT' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 7 as config_id, 'SELFURI' as column_name, '$.entities[*].selfUri' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 3. GENESYS_USERS (config_id = 8)
-- ============================================================================
-- Source: https://api.usw2.pure.cloud/api/v2/users?pageSize=500
-- Old Python: normalize_users_data() - userId, name, email, username, department, divisionId, locationId

INSERT INTO Config.json_loader_configs
SELECT
    8 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 8 as config_id, 'USERID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 8 as config_id, 'NAME' as column_name, '$.entities[*].name' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 8 as config_id, 'EMAIL' as column_name, '$.entities[*].email' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 8 as config_id, 'USERNAME' as column_name, '$.entities[*].username' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 8 as config_id, 'DEPARTMENT' as column_name, '$.entities[*].department' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 8 as config_id, 'DIVISIONID' as column_name, '$.entities[*].division.id' as json_path, 'STRING' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 8 as config_id, 'LOCATIONID' as column_name, '$.entities[*].location.id' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 4. GENESYS_WRAPUP_CODES (config_id = 9)
-- ============================================================================
-- Source: https://api.usw2.pure.cloud/api/v2/routing/wrapupcodes?pageSize=250

INSERT INTO Config.json_loader_configs
SELECT
    9 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'WRAPUPCODEID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'NAME' as column_name, '$.entities[*].name' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'DIVISIONID' as column_name, '$.entities[*].division.id' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'DESCRIPTION' as column_name, '$.entities[*].description' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'DATECREATED' as column_name, '$.entities[*].dateCreated' as json_path, 'TIMESTAMP' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'DATEMODIFIED' as column_name, '$.entities[*].dateModified' as json_path, 'TIMESTAMP' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'CREATEDBY' as column_name, '$.entities[*].createdBy' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'MODIFIEDBY' as column_name, '$.entities[*].modifiedBy' as json_path, 'STRING' as data_type, 8 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 9 as config_id, 'SELFURI' as column_name, '$.entities[*].selfUri' as json_path, 'STRING' as data_type, 9 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 5. GENESYS_CONVERSATIONS (config_id = 2) - Already created
-- ============================================================================
-- This config was created earlier with config_id = 2

-- ============================================================================
-- 6. GENESYS_CONVERSATIONS_PARTICIPANTS (config_id = 1 or create new)
-- ============================================================================
-- Already created as GENESYS_CONVERSATIONS_PARTICIPANTS with config_id = 1

-- ============================================================================
-- 7. GENESYS_CONVERSATIONS_SESS (config_id = 10)
-- ============================================================================
-- Old Python: sessions_df with columns from normalize_conversations_data

INSERT INTO Config.json_loader_configs
SELECT
    10 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'ANI' as column_name, '$.conversations[*].participants[*].sessions[*].ani' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'DIRECTION' as column_name, '$.conversations[*].participants[*].sessions[*].direction' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'DNIS' as column_name, '$.conversations[*].participants[*].sessions[*].dnis' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'EDGEID' as column_name, '$.conversations[*].participants[*].sessions[*].edgeId' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'MEDIATYPE' as column_name, '$.conversations[*].participants[*].sessions[*].mediaType' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'PROTOCOLCALLID' as column_name, '$.conversations[*].participants[*].sessions[*].protocolCallId' as json_path, 'STRING' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'PROVIDER' as column_name, '$.conversations[*].participants[*].sessions[*].provider' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'RECORDING' as column_name, '$.conversations[*].participants[*].sessions[*].recording' as json_path, 'BOOLEAN' as data_type, 8 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'SESSIONDNIS' as column_name, '$.conversations[*].participants[*].sessions[*].sessionDnis' as json_path, 'STRING' as data_type, 9 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'SESSIONID' as column_name, '$.conversations[*].participants[*].sessions[*].sessionId' as json_path, 'STRING' as data_type, 10 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'PARTICIPANTID' as column_name, '$.conversations[*].participants[*].participantId' as json_path, 'STRING' as data_type, 11 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'CONVERSATIONID' as column_name, '$.conversations[*].conversationId' as json_path, 'STRING' as data_type, 12 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 10 as config_id, 'ACTIVESKILLIDS' as column_name, '$.conversations[*].participants[*].sessions[*].activeSkillIds' as json_path, 'ARRAY<STRING>' as data_type, 13 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 8. GENESYS_CONVERSATIONS_SESS_METRICS (config_id = 11)
-- ============================================================================

INSERT INTO Config.json_loader_configs
SELECT
    11 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 11 as config_id, 'CONVERSATIONID' as column_name, '$.conversations[*].conversationId' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 11 as config_id, 'PARTICIPANTID' as column_name, '$.conversations[*].participants[*].participantId' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 11 as config_id, 'SESSIONID' as column_name, '$.conversations[*].participants[*].sessions[*].sessionId' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 11 as config_id, 'NAME' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].name' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 11 as config_id, 'VALUE' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].value' as json_path, 'DOUBLE' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 11 as config_id, 'EMITDATE' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].emitDate' as json_path, 'TIMESTAMP' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 9. GENESYS_CONVERSATIONS_SESS_SEGMENTS (config_id = 12)
-- ============================================================================

INSERT INTO Config.json_loader_configs
SELECT
    12 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'CONFERENCE' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].conference' as json_path, 'BOOLEAN' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'SEGMENTEND' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentEnd' as json_path, 'TIMESTAMP' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'SEGMENTSTART' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentStart' as json_path, 'TIMESTAMP' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'SEGMENTTYPE' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentType' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'SESSIONID' as column_name, '$.conversations[*].participants[*].sessions[*].sessionId' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'PARTICIPANTID' as column_name, '$.conversations[*].participants[*].participantId' as json_path, 'STRING' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'CONVERSATIONID' as column_name, '$.conversations[*].conversationId' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'DISCONNECTTYPE' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].disconnectType' as json_path, 'STRING' as data_type, 8 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'QUEUEID' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].queueId' as json_path, 'STRING' as data_type, 9 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'WRAPUPCODE' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].wrapUpCode' as json_path, 'STRING' as data_type, 10 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 12 as config_id, 'ERRORCODE' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].errorCode' as json_path, 'STRING' as data_type, 11 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 10. GENESYS_USER_PRESENCE (config_id = 13)
-- ============================================================================
-- Source: User details job API results

INSERT INTO Config.json_loader_configs
SELECT
    13 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 13 as config_id, 'USERID' as column_name, '$.userDetails[*].userId' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 13 as config_id, 'STARTTIME' as column_name, '$.userDetails[*].primaryPresence[*].startTime' as json_path, 'TIMESTAMP' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 13 as config_id, 'ENDTIME' as column_name, '$.userDetails[*].primaryPresence[*].endTime' as json_path, 'TIMESTAMP' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 13 as config_id, 'SYSTEMPRESENCE' as column_name, '$.userDetails[*].primaryPresence[*].systemPresence' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 13 as config_id, 'ORGANIZATIONPRESENCEID' as column_name, '$.userDetails[*].primaryPresence[*].organizationPresenceId' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 11. GENESYS_USER_ROUTING (config_id = 14)
-- ============================================================================

INSERT INTO Config.json_loader_configs
SELECT
    14 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 14 as config_id, 'USERID' as column_name, '$.userDetails[*].userId' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 14 as config_id, 'STARTTIME' as column_name, '$.userDetails[*].routingStatus[*].startTime' as json_path, 'TIMESTAMP' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 14 as config_id, 'ENDTIME' as column_name, '$.userDetails[*].routingStatus[*].endTime' as json_path, 'TIMESTAMP' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 14 as config_id, 'ROUTINGSTATUS' as column_name, '$.userDetails[*].routingStatus[*].routingStatus' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- 12. GENESYS_WRAPUP_CODES_DIVISION (config_id = 16)
-- ============================================================================
-- Division information extracted from wrapup codes
-- Old Python: wrapupcode_division_df from normalize_wrapupcodes_data

INSERT INTO Config.json_loader_configs
SELECT
    16 as config_id,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 16 as config_id, 'WRAPUPCODEID' as column_name, '$.entities[*].id' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 16 as config_id, 'DIVISIONID' as column_name, '$.entities[*].division.id' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 16 as config_id, 'DIVISIONNAME' as column_name, '$.entities[*].division.name' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT
    c.config_id,
    c.config_name,
    c.source_path,
    c.target_table,
    COUNT(cm.mapping_id) as column_count,
    c.enabled,
    c.schedule_frequency
FROM Config.json_loader_configs c
LEFT JOIN Config.json_loader_column_mappings cm ON c.config_id = cm.config_id
WHERE c.config_id >= 6
GROUP BY c.config_id, c.config_name, c.source_path, c.target_table, c.enabled, c.schedule_frequency
ORDER BY c.config_id;
