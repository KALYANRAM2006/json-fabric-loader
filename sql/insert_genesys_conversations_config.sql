-- Spark SQL INSERT statements for Genesys_Conversations configuration
-- Run this in a Fabric Lakehouse notebook

-- Insert main configuration record
INSERT INTO config.json_loader_configs (
    config_id,
    config_name,
    enabled,
    source_type,
    source_path,
    source_multiline,
    source_is_array,
    target_schema,
    target_table,
    load_mode,
    merge_keys,
    where_clause,
    custom_transforms,
    schedule_frequency,
    created_date,
    modified_date,
    created_by
)
VALUES (
    2,  -- config_id (using 2 since 1 is already used)
    'Genesys_Conversations',
    1,  -- enabled
    'lakehouse',
    'Files/Genesys/conversations/*/*.json',
    1,  -- multiline = true
    0,  -- is_array = false
    'dbo',
    'Genesys_Conversations',
    'append',
    NULL,  -- merge_keys
    NULL,  -- where_clause
    NULL,  -- custom_transforms
    'manual',
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    'System'
);

-- Insert column mappings for Genesys_Conversations (config_id = 2)
INSERT INTO config.json_loader_column_mappings (
    mapping_id,
    config_id,
    column_name,
    json_path,
    data_type,
    ordinal_position,
    created_date
)
VALUES
    (21, 2, 'conversationEnd', '$.conversations[*].conversationEnd', 'TIMESTAMP', 1, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (22, 2, 'conversationId', '$.conversations[*].conversationId', 'STRING', 2, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (23, 2, 'conversationStart', '$.conversations[*].conversationStart', 'TIMESTAMP', 3, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (24, 2, 'divisionIds', '$.conversations[*].divisionIds', 'ARRAY<STRING>', 4, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (25, 2, 'mediaStatsMinConversationMos', '$.conversations[*].mediaStatsMinConversationMos', 'DOUBLE', 5, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (26, 2, 'mediaStatsMinConversationRFactor', '$.conversations[*].mediaStatsMinConversationRFactor', 'DOUBLE', 6, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (27, 2, 'originatingDirection', '$.conversations[*].originatingDirection', 'STRING', 7, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (28, 2, 'conferenceStart', '$.conversations[*].conferenceStart', 'TIMESTAMP', 8, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'));

-- Verify the inserts
SELECT * FROM config.json_loader_configs WHERE config_id = 2;
SELECT * FROM config.json_loader_column_mappings WHERE config_id = 2 ORDER BY ordinal_position;
