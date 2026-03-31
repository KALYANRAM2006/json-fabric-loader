-- ============================================================================
-- Spark SQL Configuration: GENESYS_PARTICIPANTS (config_id = 15)
-- ============================================================================
-- Run this in a Fabric Lakehouse notebook connected to lk_Genesys
-- This combines participant, session, mediaEndpointStats, metrics, and segments

-- ⚠️ IMPORTANT: Check if config_id = 15 already exists
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_id = 15;
-- If exists_count > 0, config_id = 15 is already taken!

-- Check if config_name already exists
SELECT COUNT(*) as exists_count
FROM Config.json_loader_configs
WHERE config_name = 'GENESYS_PARTICIPANTS';
-- If exists_count > 0, this config already exists!

-- ============================================================================
-- INSERT with config_id = 15 (Delta Lake compatible)
-- ============================================================================

-- Insert main configuration
INSERT INTO Config.json_loader_configs
SELECT
    15 as config_id,
    'GENESYS_PARTICIPANTS' as config_name,
    1 as enabled,
    'lakehouse' as source_type,
    'Files/Genesys/conversations/*/*.json' as source_path,
    1 as source_multiline,
    0 as source_is_array,
    'dbo' as target_schema,
    'GENESYS_PARTICIPANTS' as target_table,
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
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'externalContactId' as column_name, '$.conversations[*].participants[*].externalContactId' as json_path, 'STRING' as data_type, 1 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'participantId' as column_name, '$.conversations[*].participants[*].participantId' as json_path, 'STRING' as data_type, 2 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'participantName' as column_name, '$.conversations[*].participants[*].participantName' as json_path, 'STRING' as data_type, 3 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'purpose' as column_name, '$.conversations[*].participants[*].purpose' as json_path, 'STRING' as data_type, 4 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'ani' as column_name, '$.conversations[*].participants[*].sessions[*].ani' as json_path, 'STRING' as data_type, 5 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'direction' as column_name, '$.conversations[*].participants[*].sessions[*].direction' as json_path, 'STRING' as data_type, 6 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'dnis' as column_name, '$.conversations[*].participants[*].sessions[*].dnis' as json_path, 'STRING' as data_type, 7 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'edgeId' as column_name, '$.conversations[*].participants[*].sessions[*].edgeId' as json_path, 'STRING' as data_type, 8 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'eligibleAgentCounts' as column_name, '$.conversations[*].participants[*].sessions[*].eligibleAgentCounts' as json_path, 'ARRAY<STRING>' as data_type, 9 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'mediaType' as column_name, '$.conversations[*].participants[*].sessions[*].mediaType' as json_path, 'STRING' as data_type, 10 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'protocolCallId' as column_name, '$.conversations[*].participants[*].sessions[*].protocolCallId' as json_path, 'STRING' as data_type, 11 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'provider' as column_name, '$.conversations[*].participants[*].sessions[*].provider' as json_path, 'STRING' as data_type, 12 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'recording' as column_name, '$.conversations[*].participants[*].sessions[*].recording' as json_path, 'BOOLEAN' as data_type, 13 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'remoteNameDisplayable' as column_name, '$.conversations[*].participants[*].sessions[*].remoteNameDisplayable' as json_path, 'STRING' as data_type, 14 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'requestedRoutings' as column_name, '$.conversations[*].participants[*].sessions[*].requestedRoutings' as json_path, 'ARRAY<STRING>' as data_type, 15 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'selectedAgentId' as column_name, '$.conversations[*].participants[*].sessions[*].selectedAgentId' as json_path, 'STRING' as data_type, 16 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'sessionDnis' as column_name, '$.conversations[*].participants[*].sessions[*].sessionDnis' as json_path, 'STRING' as data_type, 17 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'sessionId' as column_name, '$.conversations[*].participants[*].sessions[*].sessionId' as json_path, 'STRING' as data_type, 18 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'usedRouting' as column_name, '$.conversations[*].participants[*].sessions[*].usedRouting' as json_path, 'STRING' as data_type, 19 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'codecs' as column_name, '$.conversations[*].participants[*].sessions[*].mediaEndpointStats[*].codecs' as json_path, 'ARRAY<STRING>' as data_type, 20 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'eventTime' as column_name, '$.conversations[*].participants[*].sessions[*].mediaEndpointStats[*].eventTime' as json_path, 'TIMESTAMP' as data_type, 21 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'maxLatencyMs' as column_name, '$.conversations[*].participants[*].sessions[*].mediaEndpointStats[*].maxLatencyMs' as json_path, 'INT' as data_type, 22 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'minMos' as column_name, '$.conversations[*].participants[*].sessions[*].mediaEndpointStats[*].minMos' as json_path, 'DOUBLE' as data_type, 23 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'minRFactor' as column_name, '$.conversations[*].participants[*].sessions[*].mediaEndpointStats[*].minRFactor' as json_path, 'DOUBLE' as data_type, 24 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'receivedPackets' as column_name, '$.conversations[*].participants[*].sessions[*].mediaEndpointStats[*].receivedPackets' as json_path, 'INT' as data_type, 25 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'flow' as column_name, '$.conversations[*].participants[*].sessions[*].flow' as json_path, 'STRING' as data_type, 26 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'emitDate' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].emitDate' as json_path, 'TIMESTAMP' as data_type, 27 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'name' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].name' as json_path, 'STRING' as data_type, 28 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'value' as column_name, '$.conversations[*].participants[*].sessions[*].metrics[*].value' as json_path, 'INT' as data_type, 29 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'conference' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].conference' as json_path, 'BOOLEAN' as data_type, 30 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'segmentEnd' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentEnd' as json_path, 'TIMESTAMP' as data_type, 31 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'segmentStart' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentStart' as json_path, 'TIMESTAMP' as data_type, 32 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'segmentType' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].segmentType' as json_path, 'STRING' as data_type, 33 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'disconnectType' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].disconnectType' as json_path, 'STRING' as data_type, 34 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'queueId' as column_name, '$.conversations[*].participants[*].sessions[*].segments[*].queueId' as json_path, 'STRING' as data_type, 35 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'Last_Task' as column_name, '$.conversations[*].participants[*].attributes.Last Task' as json_path, 'STRING' as data_type, 36 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

INSERT INTO Config.json_loader_column_mappings
SELECT COALESCE(MAX(mapping_id), 0) + 1 as mapping_id, 15 as config_id, 'userId' as column_name, '$.conversations[*].participants[*].userId' as json_path, 'STRING' as data_type, 37 as ordinal_position, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date FROM Config.json_loader_column_mappings LIMIT 1;

-- Verification query
SELECT
    c.config_name,
    c.config_id,
    COUNT(cm.mapping_id) as column_count
FROM Config.json_loader_configs c
LEFT JOIN Config.json_loader_column_mappings cm ON c.config_id = cm.config_id
WHERE c.config_id = 15
GROUP BY c.config_name, c.config_id;
