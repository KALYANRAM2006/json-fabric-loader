"""
Universal JSON Loader Config Generator Service
===============================================
Generates loader_configs.json format from parsed JSON schema.
Supports saving to Lakehouse and testing configurations.
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class UniversalLoaderConfigService:
    """Service for generating and managing Universal JSON Loader configurations"""

    def generate_config(
        self,
        config_name: str,
        source_path: str,
        target_table: str,
        selected_columns: List[Dict],
        load_mode: str = 'overwrite',
        merge_keys: Optional[List[str]] = None,
        target_schema: str = 'dbo',
        is_array: bool = False,
        multiline: bool = True,
        where_clause: Optional[str] = None,
        enabled: bool = True,
        schedule_frequency: str = 'manual',
    ) -> Dict[str, Any]:
        """
        Generate a single configuration object in loader_configs.json format.

        Args:
            config_name: Unique name for this configuration
            source_path: Lakehouse path (Files/raw/data.json)
            target_table: Target warehouse table name
            selected_columns: List of column mappings with path, name, type
            load_mode: 'overwrite', 'append', or 'merge'
            merge_keys: List of keys for merge mode
            target_schema: Target schema (default: 'dbo')
            is_array: Is root element an array?
            multiline: Is JSON multiline?
            where_clause: Optional filter condition
            enabled: Is this config enabled?
            schedule_frequency: 'manual', 'daily', 'hourly', etc.

        Returns:
            Configuration object
        """
        # Build column mapping
        column_mapping = []
        for col in selected_columns:
            # Ensure JSON path has $ prefix for JSONPath format
            raw_path = col.get('path', '')
            json_path = f"$.{raw_path}" if raw_path and not raw_path.startswith('$') else raw_path

            column_mapping.append({
                'json_path': json_path,
                'column_name': col.get('alias', col.get('name', '')),
                'data_type': self._map_to_spark_type(col.get('spark_type', 'STRING'))
            })

        config = {
            'config_name': config_name,
            'enabled': enabled,
            'source': {
                'path': source_path,
                'type': 'lakehouse',
                'is_array': is_array,
                'multiline': multiline
            },
            'target': {
                'schema': target_schema,
                'table': target_table
            },
            'load_strategy': {
                'mode': load_mode,
                'merge_keys': merge_keys if merge_keys else None
            },
            'column_mapping': column_mapping,
            'transformations': {
                'where_clause': where_clause,
                'custom_transforms': None
            },
            'schedule': {
                'frequency': schedule_frequency
            }
        }

        return config

    def generate_multi_config_file(
        self,
        configurations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate a complete loader_configs.json file with multiple configurations.

        Args:
            configurations: List of configuration objects

        Returns:
            Complete config file structure
        """
        return {
            'configurations': configurations
        }

    def validate_config(self, config: Dict[str, Any]) -> tuple[bool, List[str]]:
        """
        Validate a configuration object.

        Returns:
            (is_valid, list_of_errors)
        """
        errors = []

        # Required fields
        if not config.get('config_name'):
            errors.append('config_name is required')

        source = config.get('source', {})
        if not source.get('path'):
            errors.append('source.path is required')

        target = config.get('target', {})
        if not target.get('table'):
            errors.append('target.table is required')

        column_mapping = config.get('column_mapping', [])
        if not column_mapping:
            errors.append('At least one column mapping is required')

        # Validate merge mode
        load_strategy = config.get('load_strategy', {})
        if load_strategy.get('mode') == 'merge':
            merge_keys = load_strategy.get('merge_keys')
            if not merge_keys or (isinstance(merge_keys, list) and len(merge_keys) == 0):
                errors.append('merge_keys are required when load_strategy.mode is "merge"')

        return (len(errors) == 0, errors)

    def _map_to_spark_type(self, spark_type: str) -> str:
        """Map internal spark types to Universal Loader format"""
        type_map = {
            'StringType': 'STRING',
            'LongType': 'BIGINT',
            'IntegerType': 'INT',
            'DoubleType': 'DOUBLE',
            'FloatType': 'FLOAT',
            'BooleanType': 'BOOLEAN',
            'DateType': 'DATE',
            'TimestampType': 'TIMESTAMP',
            'DecimalType': 'DECIMAL(18,2)',
            'ArrayType': 'ARRAY<STRING>',
        }
        return type_map.get(spark_type, 'STRING')

    def preview_data_transform(
        self,
        sample_data: Any,
        column_mapping: List[Dict],
        is_array: bool = False
    ) -> List[Dict]:
        """
        Preview how the data will look after transformation.

        Args:
            sample_data: Sample JSON data
            column_mapping: Column mappings
            is_array: Is root an array?

        Returns:
            List of transformed records
        """
        try:
            # If sample_data is a list of records, use it directly
            if isinstance(sample_data, list):
                records = sample_data[:10]  # Limit to 10 rows
            elif is_array and isinstance(sample_data, dict):
                # If it's wrapped in a key, try to find the array
                for key, value in sample_data.items():
                    if isinstance(value, list):
                        records = value[:10]
                        break
                else:
                    records = [sample_data]
            else:
                # Single object
                records = [sample_data]

            # Transform records based on column mapping
            transformed = []
            for record in records:
                row = {}
                for col_map in column_mapping:
                    json_path = col_map.get('json_path', '').lstrip('$.')
                    column_name = col_map.get('column_name', '')

                    # Extract value from nested path
                    value = self._extract_value(record, json_path)
                    row[column_name] = value

                transformed.append(row)

            return transformed

        except Exception as e:
            logger.error(f"Error previewing data transform: {e}")
            return []

    def _extract_value(self, obj: Any, path: str) -> Any:
        """Extract value from object using dot notation path"""
        try:
            parts = path.split('.')
            current = obj

            for part in parts:
                # Handle array notation [*] or [0]
                if '[' in part:
                    field_name = part.split('[')[0]
                    if field_name:
                        current = current.get(field_name) if isinstance(current, dict) else None
                    # For [*], return the whole array
                    # For [0], get first element
                    if current and isinstance(current, list):
                        if '[*]' in part:
                            return current  # Return whole array
                        elif '[0]' in part:
                            current = current[0] if len(current) > 0 else None
                else:
                    if isinstance(current, dict):
                        current = current.get(part)
                    else:
                        return None

            return current

        except Exception as e:
            logger.debug(f"Error extracting value for path '{path}': {e}")
            return None

    def merge_configs(
        self,
        existing_config_file: Dict[str, Any],
        new_configs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Merge new configurations into an existing config file.

        Args:
            existing_config_file: Existing loader_configs.json content
            new_configs: New configurations to add

        Returns:
            Merged config file
        """
        existing_configs = existing_config_file.get('configurations', [])

        # Create a set of existing config names
        existing_names = {c['config_name'] for c in existing_configs}

        # Add or update configs
        for new_config in new_configs:
            config_name = new_config['config_name']
            if config_name in existing_names:
                # Replace existing
                existing_configs = [c if c['config_name'] != config_name else new_config
                                  for c in existing_configs]
            else:
                # Add new
                existing_configs.append(new_config)

        return {
            'configurations': existing_configs
        }

    def generate_test_notebook_cell(self, config: Dict[str, Any]) -> str:
        """
        Generate a PySpark cell to test a configuration.

        Returns:
            PySpark code as string
        """
        config_name = config.get('config_name', 'test_config')
        source = config.get('source', {})
        target = config.get('target', {})
        column_mapping = config.get('column_mapping', [])

        code = f"""# Test configuration: {config_name}

# Read JSON source
source_path = "{source.get('path', '')}"
df = spark.read.option("multiline", "{str(source.get('multiline', True)).lower()}").json(source_path)

print(f"✓ Read {{df.count()}} records from {{source_path}}")

# Apply column mapping
select_exprs = []
"""

        for col_map in column_mapping:
            json_path = col_map.get('json_path', '').lstrip('$.')
            column_name = col_map.get('column_name', '')
            data_type = col_map.get('data_type', 'STRING')

            # Handle nested paths
            if '.' in json_path:
                parts = json_path.split('.')
                expr = '.'.join([f"`{p}`" for p in parts])
            else:
                expr = f"`{json_path}`"

            if data_type.upper() != 'STRING':
                expr = f"CAST({expr} AS {data_type})"

            code += f'select_exprs.append("{expr} as `{column_name}`")\n'

        code += f"""
# Transform
df.createOrReplaceTempView("source_data")
result_df = spark.sql(f"SELECT {{', '.join(select_exprs)}} FROM source_data")

print(f"✓ Mapped {{len(select_exprs)}} columns")
print("\\nPreview:")
result_df.show(10, truncate=False)

print(f"\\n📊 Target: {target.get('schema', 'dbo')}.{target.get('table', '')}")
"""

        return code
