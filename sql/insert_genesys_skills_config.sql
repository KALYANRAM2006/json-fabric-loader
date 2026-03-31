-- Spark SQL INSERT statements for GENESYS_SKILLS configuration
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
    4,  -- config_id (using 4 since 1-3 are already used)
    'GENESYS_SKILLS',
    1,  -- enabled
    'lakehouse',
    'Files/Genesys/users*.json',
    1,  -- multiline = true
    0,  -- is_array = false
    'dbo',
    'GENESYS_SKILLS',
    'append',
    NULL,  -- merge_keys
    NULL,  -- where_clause
    NULL,  -- custom_transforms
    'manual',
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    'System'
);

-- Insert column mappings for GENESYS_SKILLS (config_id = 4)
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
    (32, 4, 'ID', '$.id', 'STRING', 1, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (33, 4, 'NAME', '$.name', 'STRING', 2, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (34, 4, 'STATE', '$.state', 'STRING', 3, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (35, 4, 'VERSION', '$.version', 'INT', 4, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (36, 4, 'SELFURI', '$.selfUri', 'STRING', 5, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'));

-- Verify the inserts
SELECT * FROM config.json_loader_configs WHERE config_id = 4;
SELECT * FROM config.json_loader_column_mappings WHERE config_id = 4 ORDER BY ordinal_position;
