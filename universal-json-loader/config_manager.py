"""
Configuration Manager for Universal JSON Loader
================================================
Utility to manage JSON loader configurations via Python API.
"""

import json
from pyspark.sql import SparkSession


class ConfigManager:
    """Manage JSON Loader configurations"""

    def __init__(self):
        self.spark = SparkSession.builder.getOrCreate()

    def add_config(self, config_name, source_path, target_table,
                   column_mapping, load_mode='overwrite',
                   target_schema='dbo', merge_keys=None,
                   where_clause=None, is_array=True, multiline=True):
        """
        Add a new configuration

        Args:
            config_name: Unique name for this configuration
            source_path: Lakehouse path (Files/raw/data.json)
            target_table: Target warehouse table name
            column_mapping: List of dicts with json_path, column_name, data_type
            load_mode: 'overwrite', 'append', or 'merge'
            target_schema: Target schema (default: 'dbo')
            merge_keys: Comma-separated merge keys (for merge mode)
            where_clause: Optional filter condition
            is_array: Is root element an array?
            multiline: Is JSON multiline?

        Example:
            mgr.add_config(
                config_name='customers_daily',
                source_path='Files/raw/customers.json',
                target_table='CUSTOMERS',
                column_mapping=[
                    {'json_path': '$.id', 'column_name': 'CUSTOMER_ID', 'data_type': 'BIGINT'},
                    {'json_path': '$.name', 'column_name': 'NAME', 'data_type': 'STRING'}
                ],
                load_mode='overwrite'
            )
        """

        # Convert column mapping to JSON string
        mapping_json = json.dumps(column_mapping)

        # Get next CONFIG_ID (no auto-increment in Fabric)
        next_id_df = self.spark.sql("SELECT ISNULL(MAX(CONFIG_ID), 0) + 1 AS next_id FROM dbo.JSON_LOADER_CONFIG")
        next_id = next_id_df.first()['next_id']

        # Build INSERT statement
        insert_sql = f"""
        INSERT INTO dbo.JSON_LOADER_CONFIG
        (CONFIG_ID, CONFIG_NAME, SOURCE_PATH, SOURCE_TYPE, TARGET_SCHEMA, TARGET_TABLE,
         LOAD_MODE, MERGE_KEYS, COLUMN_MAPPING, WHERE_CLAUSE,
         IS_ARRAY, MULTILINE, ENABLED, CREATED_BY, CREATED_DATE)
        VALUES (
            {next_id},
            '{config_name}',
            '{source_path}',
            '{source_path.split(':')[0] if ':' in source_path else 'lakehouse'}',
            '{target_schema}',
            '{target_table}',
            '{load_mode}',
            {f"'{merge_keys}'" if merge_keys else 'NULL'},
            '{mapping_json.replace("'", "''")}',
            {f"'{where_clause}'" if where_clause else 'NULL'},
            {1 if is_array else 0},
            {1 if multiline else 0},
            1,
            CURRENT_USER,
            CAST(SYSDATETIME() AS DATETIME2(3))
        )
        """

        self.spark.sql(insert_sql)
        print(f"✅ Configuration '{config_name}' added successfully (CONFIG_ID: {next_id})")

    def update_config(self, config_name, **kwargs):
        """Update an existing configuration"""
        updates = []

        for key, value in kwargs.items():
            col_name = key.upper()
            if col_name == 'COLUMN_MAPPING' and isinstance(value, (list, dict)):
                value = json.dumps(value).replace("'", "''")
                updates.append(f"{col_name} = '{value}'")
            elif value is None:
                updates.append(f"{col_name} = NULL")
            elif isinstance(value, str):
                updates.append(f"{col_name} = '{value}'")
            elif isinstance(value, bool):
                updates.append(f"{col_name} = {1 if value else 0}")
            else:
                updates.append(f"{col_name} = {value}")

        if not updates:
            print("⚠️ No updates provided")
            return

        update_sql = f"""
        UPDATE dbo.JSON_LOADER_CONFIG
        SET {', '.join(updates)}
        WHERE CONFIG_NAME = '{config_name}'
        """

        self.spark.sql(update_sql)
        print(f"✅ Configuration '{config_name}' updated")

    def delete_config(self, config_name):
        """Delete a configuration"""
        self.spark.sql(f"""
            DELETE FROM dbo.JSON_LOADER_CONFIG
            WHERE CONFIG_NAME = '{config_name}'
        """)
        print(f"✅ Configuration '{config_name}' deleted")

    def disable_config(self, config_name):
        """Disable a configuration"""
        self.spark.sql(f"""
            UPDATE dbo.JSON_LOADER_CONFIG
            SET ENABLED = 0
            WHERE CONFIG_NAME = '{config_name}'
        """)
        print(f"✅ Configuration '{config_name}' disabled")

    def enable_config(self, config_name):
        """Enable a configuration"""
        self.spark.sql(f"""
            UPDATE dbo.JSON_LOADER_CONFIG
            SET ENABLED = 1
            WHERE CONFIG_NAME = '{config_name}'
        """)
        print(f"✅ Configuration '{config_name}' enabled")

    def list_configs(self, enabled_only=False):
        """List all configurations"""
        query = "SELECT * FROM dbo.JSON_LOADER_CONFIG"
        if enabled_only:
            query += " WHERE ENABLED = 1"
        query += " ORDER BY CONFIG_NAME"

        df = self.spark.sql(query)
        df.show(truncate=False)
        return df

    def get_config(self, config_name):
        """Get a specific configuration"""
        df = self.spark.sql(f"""
            SELECT * FROM dbo.JSON_LOADER_CONFIG
            WHERE CONFIG_NAME = '{config_name}'
        """)
        df.show(truncate=False, vertical=True)
        return df

    def test_config(self, config_name, limit=10):
        """
        Test a configuration by reading source and showing preview

        Args:
            config_name: Configuration to test
            limit: Number of rows to preview
        """
        config = self.spark.sql(f"""
            SELECT * FROM dbo.JSON_LOADER_CONFIG
            WHERE CONFIG_NAME = '{config_name}'
        """).first()

        if not config:
            print(f"❌ Configuration '{config_name}' not found")
            return

        print(f"🧪 Testing configuration: {config_name}")
        print(f"Source: {config.SOURCE_PATH}")
        print(f"Target: {config.TARGET_SCHEMA}.{config.TARGET_TABLE}")

        try:
            # Read source
            df = self.spark.read \
                .option("multiline", str(bool(config.MULTILINE)).lower()) \
                .json(config.SOURCE_PATH)

            print(f"✓ Read {df.count()} records from source")
            print("\nSource schema:")
            df.printSchema()

            # Apply mapping
            if config.COLUMN_MAPPING:
                columns = json.loads(config.COLUMN_MAPPING)
                select_exprs = []

                for col_map in columns:
                    json_path = col_map['json_path'].lstrip('$.')
                    column_name = col_map['column_name']
                    data_type = col_map.get('data_type', 'STRING')

                    if '.' in json_path:
                        parts = json_path.split('.')
                        expr = '.'.join([f"`{p}`" for p in parts])
                    else:
                        expr = f"`{json_path}`"

                    if data_type.upper() != 'STRING':
                        expr = f"CAST({expr} AS {data_type})"

                    select_exprs.append(f"{expr} as `{column_name}`")

                df.createOrReplaceTempView("source_test")
                mapped_df = self.spark.sql(f"SELECT {', '.join(select_exprs)} FROM source_test")

                print("\nMapped schema:")
                mapped_df.printSchema()

                print(f"\nPreview ({limit} rows):")
                mapped_df.show(limit, truncate=False)

                return mapped_df
            else:
                print(f"\nPreview ({limit} rows):")
                df.show(limit, truncate=False)
                return df

        except Exception as e:
            print(f"❌ Test failed: {str(e)}")
            import traceback
            traceback.print_exc()


# ============================================================
# Example Usage
# ============================================================

if __name__ == "__main__":
    mgr = ConfigManager()

    # Example 1: Add simple configuration
    mgr.add_config(
        config_name='test_customers',
        source_path='Files/raw/customers/customers.json',
        target_table='CUSTOMERS_STG',
        column_mapping=[
            {'json_path': '$.customer_id', 'column_name': 'CUSTOMER_ID', 'data_type': 'BIGINT'},
            {'json_path': '$.name', 'column_name': 'CUSTOMER_NAME', 'data_type': 'STRING'},
            {'json_path': '$.email', 'column_name': 'EMAIL', 'data_type': 'STRING'},
            {'json_path': '$.created_at', 'column_name': 'CREATED_AT', 'data_type': 'TIMESTAMP'}
        ],
        load_mode='overwrite'
    )

    # Example 2: Add configuration with merge
    mgr.add_config(
        config_name='test_orders',
        source_path='Files/raw/orders/*.json',
        target_table='ORDERS',
        column_mapping=[
            {'json_path': '$.order_id', 'column_name': 'ORDER_ID', 'data_type': 'BIGINT'},
            {'json_path': '$.customer.id', 'column_name': 'CUSTOMER_ID', 'data_type': 'BIGINT'},
            {'json_path': '$.order_date', 'column_name': 'ORDER_DATE', 'data_type': 'DATE'},
            {'json_path': '$.total_amount', 'column_name': 'TOTAL_AMOUNT', 'data_type': 'DECIMAL(18,2)'}
        ],
        load_mode='merge',
        merge_keys='order_id'
    )

    # List all configurations
    mgr.list_configs()

    # Test a configuration
    mgr.test_config('test_customers', limit=5)
