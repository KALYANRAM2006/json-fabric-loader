-- Spark SQL INSERT statements for GENESYS_USERS configuration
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
    5,  -- config_id (using 5 since 1-4 are already used)
    'GENESYS_USERS',
    1,  -- enabled
    'lakehouse',
    'Files/Genesys/users*.json',
    1,  -- multiline = true
    0,  -- is_array = false
    'dbo',
    'GENESYS_USERS',
    'append',
    NULL,  -- merge_keys
    NULL,  -- where_clause
    NULL,  -- custom_transforms
    'manual',
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'),
    'System'
);

-- Insert column mappings for GENESYS_USERS (config_id = 5)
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
    (37, 5, 'USERID', '$.id', 'STRING', 1, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (38, 5, 'NAME', '$.name', 'STRING', 2, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (39, 5, 'EMAIL', '$.email', 'STRING', 3, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (40, 5, 'USERNAME', '$.username', 'STRING', 4, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (41, 5, 'DEPARTMENT', '$.department', 'STRING', 5, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (42, 5, 'DIVISIONID', '$.division.id', 'STRING', 6, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss')),
    (43, 5, 'LOCATIONID', '$.LOCATIONID', 'STRING', 7, date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss'));

-- Verify the inserts
SELECT * FROM config.json_loader_configs WHERE config_id = 5;
SELECT * FROM config.json_loader_column_mappings WHERE config_id = 5 ORDER BY ordinal_position;
