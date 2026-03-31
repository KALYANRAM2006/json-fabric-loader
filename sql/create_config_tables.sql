-- ============================================================================
-- Fabric Warehouse Config Tables for Universal JSON Loader
-- ============================================================================
-- These tables store configuration data for loading JSON files into warehouse
-- tables, replacing the JSON file-based config system.
-- ============================================================================

-- Drop existing tables if they exist (for clean recreation)
DROP TABLE IF EXISTS config.json_loader_column_mappings;
DROP TABLE IF EXISTS config.json_loader_configs;

-- ============================================================================
-- Main Configuration Table
-- ============================================================================
-- Note: Fabric Warehouse has limited constraint support
-- No PRIMARY KEY, FOREIGN KEY, UNIQUE, IDENTITY, NOT NULL, or DEFAULT
CREATE TABLE config.json_loader_configs (
    config_id           INT,
    config_name         VARCHAR(255),
    enabled             BIT,

    -- Source configuration
    source_type         VARCHAR(50),
    source_path         VARCHAR(1000),
    source_multiline    BIT,
    source_is_array     BIT,

    -- Target configuration
    target_schema       VARCHAR(128),
    target_table        VARCHAR(128),

    -- Load strategy
    load_mode           VARCHAR(50),  -- append, overwrite, merge
    merge_keys          VARCHAR(500),  -- Comma-separated list for merge mode

    -- Transformations
    where_clause        VARCHAR(8000),
    custom_transforms   VARCHAR(8000),

    -- Scheduling
    schedule_frequency  VARCHAR(50),

    -- Metadata
    created_date        VARCHAR(50),
    modified_date       VARCHAR(50),
    created_by          VARCHAR(255),
    modified_by         VARCHAR(255),

    -- Execution tracking
    last_run_date       VARCHAR(50),
    last_run_status     VARCHAR(50),  -- success, failed, running
    last_run_message    VARCHAR(8000),
    last_row_count      BIGINT
);

-- ============================================================================
-- Column Mapping Table
-- ============================================================================
CREATE TABLE config.json_loader_column_mappings (
    mapping_id          INT,
    config_id           INT,
    column_name         VARCHAR(255),
    json_path           VARCHAR(1000),
    data_type           VARCHAR(50),
    ordinal_position    INT,  -- For maintaining column order

    -- Metadata
    created_date        VARCHAR(50)
);

-- Note: Fabric Warehouse doesn't support CREATE INDEX
-- Indexes are managed automatically by the system

-- ============================================================================
-- Insert sample data: GENESYS_CONVERSATIONS_PARTICIPANTS config
-- ============================================================================

-- Insert main config (config_id = 1)
-- Note: Fabric Warehouse doesn't support IDENTITY or SCOPE_IDENTITY()
-- We manually assign config_id values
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
    1,  -- config_id
    'GENESYS_CONVERSATIONS_PARTICIPANTS',
    1,  -- enabled
    'lakehouse',
    'Files/Genesys/conversations/*/*.json',
    1,  -- multiline
    0,  -- is_array
    'dbo',
    'GENESYS_CONVERSATIONS_PARTICIPANTS',
    'append',
    NULL,  -- merge_keys
    NULL,  -- where_clause
    NULL,  -- custom_transforms
    'manual',
    CONVERT(VARCHAR(50), GETDATE(), 120),
    CONVERT(VARCHAR(50), GETDATE(), 120),
    'System'
);

-- Insert column mappings (using config_id = 1)
INSERT INTO config.json_loader_column_mappings (mapping_id, config_id, column_name, json_path, data_type, ordinal_position, created_date)
VALUES
    (1, 1, 'conversationId', '$.conversations[*].conversationId', 'STRING', 1, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (2, 1, 'externalContactId', '$.conversations[*].participants[*].externalContactId', 'STRING', 2, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (3, 1, 'participantId', '$.conversations[*].participants[*].participantId', 'STRING', 3, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (4, 1, 'participantName', '$.conversations[*].participants[*].participantName', 'STRING', 4, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (5, 1, 'purpose', '$.conversations[*].participants[*].purpose', 'STRING', 5, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (6, 1, 'Last Task', '$.conversations[*].participants[*].attributes.Last Task', 'STRING', 6, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (7, 1, 'DNIS', '$.conversations[*].participants[*].attributes.DNIS', 'STRING', 7, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (8, 1, 'ANI', '$.conversations[*].participants[*].attributes.ANI', 'STRING', 8, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (9, 1, 'userId', '$.conversations[*].participants[*].userId', 'STRING', 9, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (10, 1, 'screenRecording', '$.conversations[*].participants[*].screenRecording', 'BOOLEAN', 10, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (11, 1, 'ScriptID', '$.conversations[*].participants[*].attributes.SCRIPTID', 'STRING', 11, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (12, 1, 'Provider_Name', '$.conversations[*].participants[*].attributes.Provider Name', 'STRING', 12, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (13, 1, 'Department', '$.conversations[*].participants[*].attributes.Department Message', 'STRING', 13, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (14, 1, 'ScreenPopName', '$.conversations[*].participants[*].attributes.SCREENPOPNAME', 'STRING', 14, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (15, 1, 'Provider', '$.conversations[*].participants[*].attributes.PROVIDER', 'STRING', 15, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (16, 1, 'ACD_SKILL', '$.conversations[*].participants[*].attributes.ACD SKILL', 'STRING', 16, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (17, 1, 'CLOSED_PROMPT', '$.conversations[*].participants[*].attributes.CLOSED PROMPT', 'STRING', 17, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (18, 1, 'GREETING_PROMPT', '$.conversations[*].participants[*].attributes.GREETING PROMPT', 'STRING', 18, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (19, 1, 'CALL_TYPE', '$.conversations[*].participants[*].attributes.CALLTYPE', 'STRING', 19, CONVERT(VARCHAR(50), GETDATE(), 120)),
    (20, 1, 'IVR_SKILLS', '$.conversations[*].participants[*].attributes.IVR SKILLS', 'STRING', 20, GETDATE());

-- ============================================================================
-- Verification Queries
-- ============================================================================

-- View all configs
SELECT
    config_id,
    config_name,
    enabled,
    source_path,
    target_schema + '.' + target_table AS target_table,
    load_mode,
    schedule_frequency,
    created_date
FROM config.json_loader_configs
ORDER BY config_name;

-- View column mappings for a specific config
SELECT
    c.config_name,
    cm.ordinal_position,
    cm.column_name,
    cm.json_path,
    cm.data_type
FROM config.json_loader_column_mappings cm
JOIN config.json_loader_configs c ON cm.config_id = c.config_id
WHERE c.config_name = 'GENESYS_CONVERSATIONS_PARTICIPANTS'
ORDER BY cm.ordinal_position;

-- Count mappings per config
SELECT
    c.config_name,
    COUNT(*) AS column_count
FROM config.json_loader_configs c
LEFT JOIN config.json_loader_column_mappings cm ON c.config_id = cm.config_id
GROUP BY c.config_name;
