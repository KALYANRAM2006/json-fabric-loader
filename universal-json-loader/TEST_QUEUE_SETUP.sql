-- ============================================================
-- Test Configuration for Queue JSON Files
-- ============================================================
-- This file sets up a test configuration for loading your
-- queue_8536_GI_MD_*.json files into Fabric Warehouse
-- ============================================================

-- Step 1: Insert test configuration
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_ID, CONFIG_NAME, SOURCE_PATH, SOURCE_TYPE, IS_ARRAY, MULTILINE,
 TARGET_SCHEMA, TARGET_TABLE, LOAD_MODE, ENABLED, COLUMN_MAPPING, CREATED_BY, CREATED_DATE)
VALUES (
    100,  -- Use high number to avoid conflicts
    'test_queue_data',
    'Sample Json Files/queue_8536_GI_MD_*.json',  -- Adjust path as needed
    'lakehouse',
    0,  -- IS_ARRAY = 0 (root is an object, not array)
    1,  -- MULTILINE = 1
    'dbo',
    'QUEUE_DATA_TEST',
    'overwrite',
    1,  -- ENABLED
    '[
        {"json_path": "$.queue_id", "column_name": "QUEUE_ID", "data_type": "STRING"},
        {"json_path": "$.queue_name", "column_name": "QUEUE_NAME", "data_type": "STRING"},
        {"json_path": "$.date_interval", "column_name": "DATE_INTERVAL", "data_type": "STRING"},
        {"json_path": "$.timestamp", "column_name": "TIMESTAMP", "data_type": "TIMESTAMP"},
        {"json_path": "$.total_conversations", "column_name": "TOTAL_CONVERSATIONS", "data_type": "BIGINT"}
    ]',
    CURRENT_USER,
    CAST(SYSDATETIME() AS DATETIME2(3))
);

-- ============================================================
-- Advanced Configuration: Load Conversations Array
-- ============================================================
-- If you want to explode the conversations array into separate rows,
-- you'll need to handle this in the loader logic or use a separate config

-- For nested conversations data (requires array handling in loader):
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_ID, CONFIG_NAME, SOURCE_PATH, SOURCE_TYPE, IS_ARRAY, MULTILINE,
 TARGET_SCHEMA, TARGET_TABLE, LOAD_MODE, ENABLED, COLUMN_MAPPING, CREATED_BY, CREATED_DATE)
VALUES (
    101,
    'test_queue_conversations',
    'Sample Json Files/queue_8536_GI_MD_*.json',
    'lakehouse',
    0,
    1,
    'dbo',
    'QUEUE_CONVERSATIONS_TEST',
    'overwrite',
    0,  -- DISABLED for now - enable after testing base config
    '[
        {"json_path": "$.queue_id", "column_name": "QUEUE_ID", "data_type": "STRING"},
        {"json_path": "$.queue_name", "column_name": "QUEUE_NAME", "data_type": "STRING"},
        {"json_path": "$.conversations[*].conversationId", "column_name": "CONVERSATION_ID", "data_type": "STRING"},
        {"json_path": "$.conversations[*].conversationStart", "column_name": "CONVERSATION_START", "data_type": "TIMESTAMP"},
        {"json_path": "$.conversations[*].conversationEnd", "column_name": "CONVERSATION_END", "data_type": "TIMESTAMP"},
        {"json_path": "$.conversations[*].originatingDirection", "column_name": "ORIGINATING_DIRECTION", "data_type": "STRING"}
    ]',
    CURRENT_USER,
    CAST(SYSDATETIME() AS DATETIME2(3))
);

-- ============================================================
-- Verification Queries
-- ============================================================

-- Check that configurations were inserted
SELECT CONFIG_ID, CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, ENABLED
FROM dbo.JSON_LOADER_CONFIG
WHERE CONFIG_ID IN (100, 101);

-- View the test configuration details
SELECT
    CONFIG_NAME,
    SOURCE_PATH,
    TARGET_TABLE,
    LOAD_MODE,
    IS_ARRAY,
    COLUMN_MAPPING
FROM dbo.JSON_LOADER_CONFIG
WHERE CONFIG_NAME = 'test_queue_data';

-- After running the loader, check results
-- SELECT * FROM dbo.QUEUE_DATA_TEST;

-- Check run status
-- SELECT CONFIG_NAME, LAST_RUN_TIME, LAST_RUN_STATUS, LAST_ERROR_MESSAGE
-- FROM dbo.JSON_LOADER_CONFIG
-- WHERE CONFIG_NAME = 'test_queue_data';
