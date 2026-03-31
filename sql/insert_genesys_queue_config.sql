-- Spark SQL INSERT statements for GENESYS_QUEUE configuration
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
    3,  -- config_id (using 3 since 1-2 are already used)
    'GENESYS_QUEUE',
    1,  -- enabled
    'lakehouse',
    'Files/Genesys/conversations/*/*.json',
    1,  -- multiline = true
    0,  -- is_array = false
    'dbo',
    'GENESYS_QUEUE',
    'append',
    NULL,  -- merge_keys
    NULL,  -- where_clause
    NULL,  -- custom_transforms
    'manual',
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    'System'
);

-- Insert column mappings for GENESYS_QUEUE (config_id = 3)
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
    (29, 3, 'ID', '$.queue_id', 'STRING', 1, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (30, 3, 'NAME', '$.queue_name', 'STRING', 2, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (31, 3, 'DIVISION_NAME', '$.conversations[*].participants[*].sessions[*].metrics[*].name', 'STRING', 3, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'));

-- Verify the inserts
SELECT * FROM config.json_loader_configs WHERE config_id = 3;
SELECT * FROM config.json_loader_column_mappings WHERE config_id = 3 ORDER BY ordinal_position;
