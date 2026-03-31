-- ============================================================
-- JSON Loader Configuration Table
-- Stores metadata for all JSON-to-Warehouse ETL processes
-- Microsoft Fabric Warehouse Compatible Version
-- ============================================================

-- Drop table if exists (optional - comment out if not needed)
-- DROP TABLE IF EXISTS dbo.JSON_LOADER_CONFIG;

CREATE TABLE dbo.JSON_LOADER_CONFIG (
    CONFIG_ID           INT NOT NULL,
    CONFIG_NAME         VARCHAR(200) NOT NULL,

    -- Source Configuration
    SOURCE_PATH         VARCHAR(1000) NOT NULL,        -- Lakehouse path: Files/raw/data.json or abfss://...
    SOURCE_TYPE         VARCHAR(20),                   -- lakehouse, abfss, http
    IS_ARRAY            BIT,                           -- Is root a JSON array? (1=yes, 0=no)
    MULTILINE           BIT,                           -- Multiline JSON? (1=yes, 0=no)

    -- Target Configuration
    TARGET_SCHEMA       VARCHAR(128),
    TARGET_TABLE        VARCHAR(128) NOT NULL,

    -- Load Strategy
    LOAD_MODE           VARCHAR(20),                   -- overwrite, append, merge
    MERGE_KEYS          VARCHAR(500),                  -- Comma-separated: id,date (for merge mode)

    -- Column Mapping (JSON path -> SQL column)
    -- Store as JSON: [{"json_path": "$.user.id", "column_name": "user_id", "data_type": "BIGINT"}, ...]
    COLUMN_MAPPING      VARCHAR(8000),

    -- Optional Transformations
    WHERE_CLAUSE        VARCHAR(500),                  -- Filter: date >= '2024-01-01'
    CUSTOM_TRANSFORMS   VARCHAR(8000),                 -- Custom Spark SQL expressions (JSON)

    -- Scheduling & Metadata
    ENABLED             BIT,                           -- 1=enabled, 0=disabled
    SCHEDULE_FREQUENCY  VARCHAR(50),                   -- Daily, Hourly, Manual
    LAST_RUN_TIME       DATETIME2(3),
    LAST_RUN_STATUS     VARCHAR(50),                   -- Success, Failed
    LAST_ERROR_MESSAGE  VARCHAR(8000),

    -- Audit
    CREATED_BY          VARCHAR(100),
    CREATED_DATE        DATETIME2(3),
    UPDATED_BY          VARCHAR(100),
    UPDATED_DATE        DATETIME2(3)
);

-- Note: Fabric Warehouse doesn't support traditional indexes
-- Data is automatically optimized via Delta Lake format

-- ============================================================
-- Example Configuration Records
-- ============================================================

-- Example 1: Simple JSON array
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_ID, CONFIG_NAME, SOURCE_PATH, SOURCE_TYPE, IS_ARRAY, MULTILINE,
 TARGET_SCHEMA, TARGET_TABLE, LOAD_MODE, ENABLED, COLUMN_MAPPING, CREATED_BY, CREATED_DATE)
VALUES (
    1,
    'customers_daily',
    'Files/raw/customers/customers.json',
    'lakehouse',
    1,  -- IS_ARRAY
    1,  -- MULTILINE
    'dbo',
    'CUSTOMERS_STG',
    'overwrite',
    1,  -- ENABLED
    '[
        {"json_path": "$.customer_id", "column_name": "CUSTOMER_ID", "data_type": "BIGINT"},
        {"json_path": "$.name", "column_name": "CUSTOMER_NAME", "data_type": "STRING"},
        {"json_path": "$.email", "column_name": "EMAIL", "data_type": "STRING"},
        {"json_path": "$.created_at", "column_name": "CREATED_AT", "data_type": "TIMESTAMP"}
    ]',
    CURRENT_USER,
    CAST(SYSDATETIME() AS DATETIME2(3))
);

-- Example 2: Nested JSON with merge
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_ID, CONFIG_NAME, SOURCE_PATH, SOURCE_TYPE, IS_ARRAY, MULTILINE,
 TARGET_SCHEMA, TARGET_TABLE, LOAD_MODE, MERGE_KEYS, ENABLED, COLUMN_MAPPING, CREATED_BY, CREATED_DATE)
VALUES (
    2,
    'orders_incremental',
    'Files/raw/orders/*.json',
    'lakehouse',
    1,
    1,
    'dbo',
    'ORDERS',
    'merge',
    'order_id',
    1,
    '[
        {"json_path": "$.order_id", "column_name": "ORDER_ID", "data_type": "BIGINT"},
        {"json_path": "$.customer.id", "column_name": "CUSTOMER_ID", "data_type": "BIGINT"},
        {"json_path": "$.order_date", "column_name": "ORDER_DATE", "data_type": "DATE"},
        {"json_path": "$.items[*].product_id", "column_name": "PRODUCT_IDS", "data_type": "ARRAY<STRING>"},
        {"json_path": "$.total_amount", "column_name": "TOTAL_AMOUNT", "data_type": "DECIMAL(18,2)"}
    ]',
    CURRENT_USER,
    CAST(SYSDATETIME() AS DATETIME2(3))
);

-- Example 3: With WHERE filter
INSERT INTO dbo.JSON_LOADER_CONFIG
(CONFIG_ID, CONFIG_NAME, SOURCE_PATH, SOURCE_TYPE, IS_ARRAY, MULTILINE,
 TARGET_SCHEMA, TARGET_TABLE, LOAD_MODE, WHERE_CLAUSE, ENABLED, COLUMN_MAPPING, CREATED_BY, CREATED_DATE)
VALUES (
    3,
    'transactions_2024',
    'Files/raw/transactions/transactions.json',
    'lakehouse',
    1,
    1,
    'dbo',
    'TRANSACTIONS',
    'append',
    'transaction_date >= ''2024-01-01''',
    1,
    '[
        {"json_path": "$.transaction_id", "column_name": "TRANSACTION_ID", "data_type": "STRING"},
        {"json_path": "$.transaction_date", "column_name": "TRANSACTION_DATE", "data_type": "DATE"},
        {"json_path": "$.amount", "column_name": "AMOUNT", "data_type": "DECIMAL(18,2)"}
    ]',
    CURRENT_USER,
    CAST(SYSDATETIME() AS DATETIME2(3))
);

-- ============================================================
-- Utility Queries
-- ============================================================

-- Get next available CONFIG_ID
-- SELECT ISNULL(MAX(CONFIG_ID), 0) + 1 AS NextConfigID FROM dbo.JSON_LOADER_CONFIG;

-- View all configurations
-- SELECT CONFIG_ID, CONFIG_NAME, SOURCE_PATH, TARGET_TABLE, LOAD_MODE, ENABLED, LAST_RUN_STATUS
-- FROM dbo.JSON_LOADER_CONFIG
-- ORDER BY CONFIG_ID;

-- View enabled configurations only
-- SELECT CONFIG_NAME, TARGET_TABLE, LAST_RUN_TIME, LAST_RUN_STATUS
-- FROM dbo.JSON_LOADER_CONFIG
-- WHERE ENABLED = 1
-- ORDER BY CONFIG_NAME;

-- Update run status (normally done by the loader)
-- UPDATE dbo.JSON_LOADER_CONFIG
-- SET LAST_RUN_TIME = CAST(SYSDATETIME() AS DATETIME2(3)),
--     LAST_RUN_STATUS = 'Success',
--     LAST_ERROR_MESSAGE = NULL
-- WHERE CONFIG_NAME = 'your_config_name';
