-- ============================================================================
-- Find Config Tables - Run these queries to locate your config tables
-- ============================================================================

-- 1. Show all schemas/databases
SHOW SCHEMAS;

-- 2. Show all tables in current schema
SHOW TABLES;

-- 3. Search for json_loader_configs table across all schemas
SHOW TABLES LIKE 'json_loader_configs';

-- 4. Check if the table exists with a specific pattern
SHOW TABLES LIKE '*json_loader*';

-- 5. Describe the table structure (replace SCHEMA_NAME if needed)
DESCRIBE EXTENDED json_loader_configs;

-- 6. Check current database/schema
SELECT current_database();

-- 7. Try to select from the table directly (without schema prefix)
SELECT COUNT(*) FROM json_loader_configs;

-- ============================================================================
-- Once you find the correct schema, use one of these formats:
-- ============================================================================
-- Format 1: No schema prefix (if table is in current/default schema)
--   INSERT INTO json_loader_configs ...
--
-- Format 2: With schema prefix
--   INSERT INTO your_schema_name.json_loader_configs ...
--
-- Format 3: With lakehouse ID (if shown in error)
--   INSERT INTO lakehouse_id.json_loader_configs ...
