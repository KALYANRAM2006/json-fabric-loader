"""
Service for managing Universal Loader configs in Fabric Warehouse
"""

import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import pyodbc

logger = logging.getLogger(__name__)


class WarehouseConfigService:
    """Service to manage loader configs in Fabric Warehouse tables"""

    def __init__(self, connection_string: str):
        """
        Initialize with warehouse connection string

        Args:
            connection_string: ODBC connection string for Fabric Warehouse
                Example: "Driver={ODBC Driver 18 for SQL Server};Server=<server>;Database=<db>;..."
        """
        self.connection_string = connection_string

    def get_next_config_id(self) -> int:
        """Get the next available config_id"""
        try:
            with pyodbc.connect(self.connection_string) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT ISNULL(MAX(config_id), 0) + 1 FROM {schema}.json_loader_configs")
                result = cursor.fetchone()
                return result[0] if result else 1
        except Exception as e:
            logger.error(f"Error getting next config_id: {e}")
            return 1

    def get_next_mapping_id(self) -> int:
        """Get the next available mapping_id"""
        try:
            with pyodbc.connect(self.connection_string) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT ISNULL(MAX(mapping_id), 0) + 1 FROM config.json_loader_column_mappings")
                result = cursor.fetchone()
                return result[0] if result else 1
        except Exception as e:
            logger.error(f"Error getting next mapping_id: {e}")
            return 1

    def save_config(self, config_data: Dict) -> Tuple[bool, str, Optional[int]]:
        """
        Save a configuration to the warehouse

        Args:
            config_data: Configuration dictionary with structure:
                {
                    "config_name": str,
                    "enabled": bool,
                    "source": {"type": str, "path": str, "multiline": bool, "is_array": bool},
                    "target": {"schema": str, "table": str},
                    "load_strategy": {"mode": str, "merge_keys": str or list},
                    "transformations": {"where_clause": str, "custom_transforms": str},
                    "schedule": {"frequency": str},
                    "column_mapping": [
                        {"column_name": str, "json_path": str, "data_type": str}
                    ]
                }

        Returns:
            Tuple of (success: bool, message: str, config_id: Optional[int])
        """
        try:
            # Get next config_id
            config_id = self.get_next_config_id()

            # Parse config data
            config_name = config_data.get('config_name')
            if not config_name:
                return False, "config_name is required", None

            enabled = 1 if config_data.get('enabled', True) else 0

            source = config_data.get('source', {})
            source_type = source.get('type', 'lakehouse')
            source_path = source.get('path', '')
            source_multiline = 1 if source.get('multiline', True) else 0
            source_is_array = 1 if source.get('is_array', False) else 0

            target = config_data.get('target', {})
            target_schema = target.get('schema', 'dbo')
            target_table = target.get('table', '')

            load_strategy = config_data.get('load_strategy', {})
            load_mode = load_strategy.get('mode', 'append')
            merge_keys = load_strategy.get('merge_keys')
            if isinstance(merge_keys, list):
                merge_keys = ','.join(merge_keys)

            transformations = config_data.get('transformations', {})
            where_clause = transformations.get('where_clause')
            custom_transforms = transformations.get('custom_transforms')

            schedule = config_data.get('schedule', {})
            schedule_frequency = schedule.get('frequency', 'manual')

            created_by = config_data.get('created_by', 'WebUI')

            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            # Insert main config
            with pyodbc.connect(self.connection_string) as conn:
                cursor = conn.cursor()

                # Check if config_name already exists
                cursor.execute(
                    "SELECT config_id FROM {schema}.json_loader_configs WHERE config_name = ?",
                    (config_name,)
                )
                existing = cursor.fetchone()
                if existing:
                    return False, f"Configuration '{config_name}' already exists", None

                # Insert main config
                cursor.execute("""
                    INSERT INTO {schema}.json_loader_configs (
                        config_id, config_name, enabled,
                        source_type, source_path, source_multiline, source_is_array,
                        target_schema, target_table,
                        load_mode, merge_keys,
                        where_clause, custom_transforms,
                        schedule_frequency,
                        created_date, modified_date, created_by
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    config_id, config_name, enabled,
                    source_type, source_path, source_multiline, source_is_array,
                    target_schema, target_table,
                    load_mode, merge_keys,
                    where_clause, custom_transforms,
                    schedule_frequency,
                    now, now, created_by
                ))

                # Insert column mappings
                column_mapping = config_data.get('column_mapping', [])
                if column_mapping:
                    mapping_id = self.get_next_mapping_id()

                    for idx, col_map in enumerate(column_mapping):
                        cursor.execute("""
                            INSERT INTO config.json_loader_column_mappings (
                                mapping_id, config_id, column_name, json_path,
                                data_type, ordinal_position, created_date
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (
                            mapping_id + idx,
                            config_id,
                            col_map.get('column_name'),
                            col_map.get('json_path'),
                            col_map.get('data_type', 'STRING'),
                            idx + 1,
                            now
                        ))

                conn.commit()

            logger.info(f"Saved config '{config_name}' with ID {config_id} and {len(column_mapping)} column mappings")
            return True, f"Configuration saved successfully with ID {config_id}", config_id

        except Exception as e:
            logger.error(f"Error saving config to warehouse: {e}")
            return False, f"Error saving configuration: {str(e)}", None

    def list_configs(self) -> Tuple[bool, str, Optional[List[Dict]]]:
        """
        List all configurations from the warehouse

        Returns:
            Tuple of (success: bool, message: str, configs: Optional[List[Dict]])
        """
        try:
            with pyodbc.connect(self.connection_string) as conn:
                cursor = conn.cursor()

                # Get all configs
                cursor.execute("""
                    SELECT
                        config_id, config_name, enabled,
                        source_path, target_schema, target_table,
                        load_mode, schedule_frequency,
                        created_date, last_run_date, last_run_status, last_row_count
                    FROM {schema}.json_loader_configs
                    ORDER BY config_name
                """)

                configs = []
                for row in cursor.fetchall():
                    configs.append({
                        'config_id': row[0],
                        'config_name': row[1],
                        'enabled': bool(row[2]),
                        'source_path': row[3],
                        'target_table': f"{row[4]}.{row[5]}",
                        'load_mode': row[6],
                        'schedule_frequency': row[7],
                        'created_date': row[8],
                        'last_run_date': row[9],
                        'last_run_status': row[10],
                        'last_row_count': row[11]
                    })

                return True, "Configs retrieved successfully", configs

        except Exception as e:
            logger.error(f"Error listing configs from warehouse: {e}")
            return False, f"Error listing configurations: {str(e)}", None

    def get_config(self, config_name: str) -> Tuple[bool, str, Optional[Dict]]:
        """
        Get a specific configuration with all its column mappings

        Args:
            config_name: Name of the configuration to retrieve

        Returns:
            Tuple of (success: bool, message: str, config: Optional[Dict])
        """
        try:
            with pyodbc.connect(self.connection_string) as conn:
                cursor = conn.cursor()

                # Get main config
                cursor.execute("""
                    SELECT
                        config_id, config_name, enabled,
                        source_type, source_path, source_multiline, source_is_array,
                        target_schema, target_table,
                        load_mode, merge_keys,
                        where_clause, custom_transforms,
                        schedule_frequency,
                        created_date, modified_date
                    FROM {schema}.json_loader_configs
                    WHERE config_name = ?
                """, (config_name,))

                row = cursor.fetchone()
                if not row:
                    return False, f"Configuration '{config_name}' not found", None

                config = {
                    'config_id': row[0],
                    'config_name': row[1],
                    'enabled': bool(row[2]),
                    'source': {
                        'type': row[3],
                        'path': row[4],
                        'multiline': bool(row[5]),
                        'is_array': bool(row[6])
                    },
                    'target': {
                        'schema': row[7],
                        'table': row[8]
                    },
                    'load_strategy': {
                        'mode': row[9],
                        'merge_keys': row[10].split(',') if row[10] else None
                    },
                    'transformations': {
                        'where_clause': row[11],
                        'custom_transforms': row[12]
                    },
                    'schedule': {
                        'frequency': row[13]
                    },
                    'created_date': row[14],
                    'modified_date': row[15],
                    'column_mapping': []
                }

                # Get column mappings
                cursor.execute("""
                    SELECT column_name, json_path, data_type, ordinal_position
                    FROM config.json_loader_column_mappings
                    WHERE config_id = ?
                    ORDER BY ordinal_position
                """, (row[0],))

                for mapping_row in cursor.fetchall():
                    config['column_mapping'].append({
                        'column_name': mapping_row[0],
                        'json_path': mapping_row[1],
                        'data_type': mapping_row[2]
                    })

                return True, "Config retrieved successfully", config

        except Exception as e:
            logger.error(f"Error getting config from warehouse: {e}")
            return False, f"Error retrieving configuration: {str(e)}", None

    def delete_config(self, config_name: str) -> Tuple[bool, str]:
        """
        Delete a configuration and its column mappings

        Args:
            config_name: Name of the configuration to delete

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            with pyodbc.connect(self.connection_string) as conn:
                cursor = conn.cursor()

                # Get config_id
                cursor.execute(
                    "SELECT config_id FROM {schema}.json_loader_configs WHERE config_name = ?",
                    (config_name,)
                )
                row = cursor.fetchone()
                if not row:
                    return False, f"Configuration '{config_name}' not found"

                config_id = row[0]

                # Delete column mappings first
                cursor.execute(
                    "DELETE FROM config.json_loader_column_mappings WHERE config_id = ?",
                    (config_id,)
                )

                # Delete config
                cursor.execute(
                    "DELETE FROM {schema}.json_loader_configs WHERE config_id = ?",
                    (config_id,)
                )

                conn.commit()

                logger.info(f"Deleted config '{config_name}'")
                return True, f"Configuration '{config_name}' deleted successfully"

        except Exception as e:
            logger.error(f"Error deleting config from warehouse: {e}")
            return False, f"Error deleting configuration: {str(e)}"

    @staticmethod
    def generate_sql_script(config_data: Dict, config_id: Optional[int] = None, schema: str = 'Config') -> str:
        """
        Generate Spark SQL INSERT statements for a configuration (without executing)

        Args:
            config_data: Configuration dictionary
            config_id: Optional config_id to use (if None, auto-generates)
            schema: Schema name for config tables (default: 'Config')

        Returns:
            Spark SQL script as string
        """
        # Parse config data
        config_name = config_data.get('config_name', 'UNNAMED')
        enabled = 1 if config_data.get('enabled', True) else 0

        source = config_data.get('source', {})
        source_type = source.get('type', 'lakehouse')
        source_path = source.get('path', '')
        source_multiline = 1 if source.get('multiline', True) else 0
        source_is_array = 1 if source.get('is_array', False) else 0

        target = config_data.get('target', {})
        target_schema = target.get('schema', 'dbo')
        target_table = target.get('table', '')

        load_strategy = config_data.get('load_strategy', {})
        load_mode = load_strategy.get('mode', 'append')
        merge_keys = load_strategy.get('merge_keys')
        if isinstance(merge_keys, list):
            merge_keys = ','.join(merge_keys)
        merge_keys_value = f"'{merge_keys}'" if merge_keys else 'NULL'

        transformations = config_data.get('transformations', {})
        where_clause = transformations.get('where_clause')
        where_clause_value = f"'{where_clause}'" if where_clause else 'NULL'
        custom_transforms = transformations.get('custom_transforms')
        custom_transforms_value = f"'{custom_transforms}'" if custom_transforms else 'NULL'

        schedule = config_data.get('schedule', {})
        schedule_frequency = schedule.get('frequency', 'manual')

        created_by = config_data.get('created_by', 'WebUI')

        # Build Spark SQL script with auto-generated IDs using INSERT INTO ... SELECT
        sql_lines = [
            "-- ============================================================================",
            f"-- Spark SQL Configuration: {config_name}",
            "-- ============================================================================",
            "-- Run this in a Fabric Lakehouse notebook",
            "",
            "-- ⚠️ IMPORTANT: Check if configuration already exists before running",
            f"SELECT COUNT(*) as exists_count FROM {schema}.json_loader_configs WHERE config_name = '{config_name}';",
            "-- If exists_count > 0, this config already exists!",
            "-- Either DELETE the existing config first, or change the config_name to make it unique.",
            "",
            "-- To delete existing config (if needed):",
            f"-- DELETE FROM {schema}.json_loader_column_mappings WHERE config_id = (SELECT config_id FROM {schema}.json_loader_configs WHERE config_name = '{config_name}');",
            f"-- DELETE FROM {schema}.json_loader_configs WHERE config_name = '{config_name}';",
            "",
            "-- Check current max config_id (your new config will get max + 1)",
            f"SELECT COALESCE(MAX(config_id), 0) as current_max_config_id FROM {schema}.json_loader_configs;",
            "",
            "-- ============================================================================",
            "-- INSERT with auto-generated config_id using SELECT (Delta Lake compatible)",
            "-- ============================================================================",
            "",
            "-- Insert main configuration",
            f"INSERT INTO {schema}.json_loader_configs",
            "SELECT",
            f"    COALESCE(MAX(config_id), 0) + 1 as config_id,",
            f"    '{config_name}' as config_name,",
            f"    {enabled} as enabled,",
            f"    '{source_type}' as source_type,",
            f"    '{source_path}' as source_path,",
            f"    {source_multiline} as source_multiline,",
            f"    {source_is_array} as source_is_array,",
            f"    '{target_schema}' as target_schema,",
            f"    '{target_table}' as target_table,",
            f"    '{load_mode}' as load_mode,",
            f"    {merge_keys_value} as merge_keys,",
            f"    {where_clause_value} as where_clause,",
            f"    {custom_transforms_value} as custom_transforms,",
            f"    '{schedule_frequency}' as schedule_frequency,",
            "    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date,",
            "    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as modified_date,",
            f"    '{created_by}' as created_by,",
            "    NULL as modified_by,",
            "    NULL as last_run_date,",
            "    NULL as last_run_status,",
            "    NULL as last_run_message,",
            "    CAST(NULL AS BIGINT) as last_row_count",
            f"FROM {schema}.json_loader_configs",
            "LIMIT 1;",
            ""
        ]

        # Add column mappings
        column_mapping = config_data.get('column_mapping', [])
        if column_mapping:
            sql_lines.append("")
            sql_lines.append("-- Insert column mappings (mapping_id auto-generated, Delta Lake compatible)")

            for idx, col_map in enumerate(column_mapping):
                column_name = col_map.get('column_name', '').replace("'", "''")  # Escape quotes
                json_path = col_map.get('json_path', '').replace("'", "''")
                data_type = col_map.get('data_type', 'STRING')

                sql_lines.extend([
                    f"INSERT INTO {schema}.json_loader_column_mappings",
                    "SELECT",
                    f"    COALESCE(MAX(mapping_id), 0) + 1 as mapping_id,",
                    f"    (SELECT MAX(config_id) FROM {schema}.json_loader_configs WHERE config_name = '{config_name}') as config_id,",
                    f"    '{column_name}' as column_name,",
                    f"    '{json_path}' as json_path,",
                    f"    '{data_type}' as data_type,",
                    f"    {idx + 1} as ordinal_position,",
                    "    date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss') as created_date",
                    f"FROM {schema}.json_loader_column_mappings",
                    "LIMIT 1;",
                    ""
                ])

        sql_lines.extend([
            "",
            "-- Verification query",
            "SELECT",
            "    c.config_name,",
            "    c.config_id,",
            "    COUNT(cm.mapping_id) as column_count",
            f"FROM {schema}.json_loader_configs c",
            f"LEFT JOIN {schema}.json_loader_column_mappings cm ON c.config_id = cm.config_id",
            f"WHERE c.config_name = '{config_name}'",
            "GROUP BY c.config_name, c.config_id;",
            ""
        ])

        return "\n".join(sql_lines)

    @staticmethod
    def split_sql_for_execution(sql_script: str) -> list:
        """
        Split SQL script into individual executable statements
        Filters out comments and empty lines

        Args:
            sql_script: Full SQL script string

        Returns:
            List of executable SQL statements
        """
        statements = []
        current_statement = []

        for line in sql_script.split('\n'):
            stripped = line.strip()

            # Skip comment lines and section separators
            if stripped.startswith('--') or stripped.startswith('=') or not stripped:
                continue

            current_statement.append(line)

            # If line ends with semicolon, it's the end of a statement
            if stripped.endswith(';'):
                stmt = '\n'.join(current_statement)
                statements.append(stmt)
                current_statement = []

        # Add any remaining statement
        if current_statement:
            stmt = '\n'.join(current_statement)
            if stmt.strip():
                statements.append(stmt)

        return statements
