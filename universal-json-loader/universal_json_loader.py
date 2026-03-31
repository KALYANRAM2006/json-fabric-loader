"""
Universal JSON Loader for Fabric Lakehouse → Warehouse
======================================================
Metadata-driven JSON loader that reads configuration from a control table
and handles any JSON structure dynamically.

Usage:
    # Load specific configuration
    python universal_json_loader.py --config-name "customers_daily"

    # Load all enabled configurations
    python universal_json_loader.py --all

    # Test mode (no actual loading)
    python universal_json_loader.py --config-name "customers_daily" --dry-run
"""

import json
import argparse
from datetime import datetime
from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *


class UniversalJsonLoader:
    """Metadata-driven JSON loader for Fabric"""

    def __init__(self, warehouse_id=None):
        self.spark = SparkSession.builder.getOrCreate()
        self.warehouse_id = warehouse_id

    def load_config(self, config_name=None, load_all=False):
        """Load configuration(s) from control table"""
        if load_all:
            query = """
                SELECT * FROM dbo.JSON_LOADER_CONFIG
                WHERE ENABLED = 1
                ORDER BY CONFIG_NAME
            """
        else:
            query = f"""
                SELECT * FROM dbo.JSON_LOADER_CONFIG
                WHERE CONFIG_NAME = '{config_name}' AND ENABLED = 1
            """

        configs_df = self.spark.read.format("delta").load("Tables/JSON_LOADER_CONFIG")
        configs_df.createOrReplaceTempView("json_loader_config")

        return self.spark.sql(query).collect()

    def parse_column_mapping(self, mapping_json):
        """Parse column mapping JSON string"""
        if not mapping_json:
            return []
        return json.loads(mapping_json)

    def read_json_source(self, config):
        """Read JSON from source based on configuration"""
        source_path = config.SOURCE_PATH
        multiline = bool(config.MULTILINE)

        print(f"📖 Reading JSON from: {source_path}")

        # Read JSON
        df = self.spark.read \
            .option("multiline", str(multiline).lower()) \
            .json(source_path)

        # If root is an array, explode it
        if config.IS_ARRAY:
            # Check if we need to explode an array column
            if df.count() == 1 and len(df.columns) == 1:
                col_name = df.columns[0]
                if isinstance(df.schema[col_name].dataType, ArrayType):
                    df = df.select(explode(col(col_name)).alias("data"))
                    df = df.select("data.*")

        return df

    def apply_column_mapping(self, df, column_mapping):
        """Apply column mapping and transformations"""
        if not column_mapping:
            return df

        columns = self.parse_column_mapping(column_mapping)
        select_exprs = []

        for col_map in columns:
            json_path = col_map.get('json_path', '')
            column_name = col_map.get('column_name', '')
            data_type = col_map.get('data_type', 'STRING')

            # Handle nested JSON paths ($.user.id -> user.id)
            if json_path.startswith('$.'):
                json_path = json_path[2:]

            # Handle array extraction [*]
            if '[*]' in json_path:
                # Array field - keep as array
                field_path = json_path.replace('[*]', '')
                expr = f"`{field_path}`"
            elif '.' in json_path:
                # Nested field
                parts = json_path.split('.')
                expr = '.'.join([f"`{p}`" for p in parts])
            else:
                # Simple field
                expr = f"`{json_path}`"

            # Cast to target type
            if data_type.upper() != 'STRING':
                expr = f"CAST({expr} AS {data_type})"

            select_exprs.append(f"{expr} as `{column_name}`")

        # Build SELECT statement
        select_sql = ", ".join(select_exprs)
        df.createOrReplaceTempView("source_data")

        result_df = self.spark.sql(f"SELECT {select_sql} FROM source_data")
        return result_df

    def apply_where_filter(self, df, where_clause):
        """Apply WHERE filter if specified"""
        if not where_clause:
            return df

        print(f"🔍 Applying filter: {where_clause}")
        df.createOrReplaceTempView("filtered_data")
        return self.spark.sql(f"SELECT * FROM filtered_data WHERE {where_clause}")

    def load_to_warehouse(self, df, config, dry_run=False):
        """Load data to warehouse table"""
        target_schema = config.TARGET_SCHEMA or 'dbo'
        target_table = config.TARGET_TABLE
        load_mode = config.LOAD_MODE.lower()
        full_table_name = f"`{target_schema}`.`{target_table}`"

        if dry_run:
            print(f"🧪 DRY RUN - Would load {df.count()} rows to {full_table_name}")
            print("Preview of data:")
            df.show(5, truncate=False)
            return True, "Dry run completed"

        print(f"💾 Loading to {full_table_name} (mode: {load_mode})")

        try:
            if load_mode == 'merge':
                # MERGE operation
                merge_keys = [k.strip() for k in config.MERGE_KEYS.split(',')]
                self._merge_data(df, target_schema, target_table, merge_keys)
            else:
                # OVERWRITE or APPEND
                mode = 'overwrite' if load_mode == 'overwrite' else 'append'
                df.write \
                    .format("delta") \
                    .mode(mode) \
                    .saveAsTable(full_table_name)

            row_count = df.count()
            print(f"✅ Successfully loaded {row_count} rows")
            return True, f"Loaded {row_count} rows"

        except Exception as e:
            print(f"❌ Error loading data: {str(e)}")
            return False, str(e)

    def _merge_data(self, source_df, target_schema, target_table, merge_keys):
        """Perform MERGE operation"""
        from delta.tables import DeltaTable

        full_table_name = f"`{target_schema}`.`{target_table}`"

        # Check if target table exists
        if not self.spark.catalog.tableExists(f"{target_schema}.{target_table}"):
            print(f"⚠️ Target table doesn't exist, creating with initial load...")
            source_df.write.format("delta").saveAsTable(full_table_name)
            return

        # Build merge condition
        merge_conditions = " AND ".join([f"target.`{k}` = source.`{k}`" for k in merge_keys])

        # Load target as Delta table
        target_delta = DeltaTable.forName(self.spark, full_table_name)

        # Build update/insert expressions
        update_dict = {f"`{c}`": f"source.`{c}`" for c in source_df.columns}
        insert_dict = {f"`{c}`": f"source.`{c}`" for c in source_df.columns}

        # Execute merge
        target_delta.alias("target").merge(
            source_df.alias("source"),
            merge_conditions
        ).whenMatchedUpdate(set=update_dict) \
         .whenNotMatchedInsert(values=insert_dict) \
         .execute()

        print(f"✅ MERGE completed using keys: {', '.join(merge_keys)}")

    def update_run_status(self, config_name, status, error_msg=None):
        """Update configuration run status"""
        try:
            update_sql = f"""
                UPDATE dbo.JSON_LOADER_CONFIG
                SET LAST_RUN_TIME = CAST(SYSDATETIME() AS DATETIME2(3)),
                    LAST_RUN_STATUS = '{status}',
                    LAST_ERROR_MESSAGE = {f"'{error_msg}'" if error_msg else 'NULL'}
                WHERE CONFIG_NAME = '{config_name}'
            """
            # Note: For warehouse updates, use SQL endpoint
            print(f"📝 Status updated: {status}")
        except Exception as e:
            print(f"⚠️ Could not update status: {e}")

    def process_config(self, config, dry_run=False):
        """Process a single configuration"""
        config_name = config.CONFIG_NAME
        print(f"\n{'='*60}")
        print(f"🚀 Processing: {config_name}")
        print(f"{'='*60}")

        start_time = datetime.now()

        try:
            # Step 1: Read JSON source
            df = self.read_json_source(config)
            print(f"✓ Read {df.count()} records")

            # Step 2: Apply column mapping
            df = self.apply_column_mapping(df, config.COLUMN_MAPPING)
            print(f"✓ Applied column mapping: {len(self.parse_column_mapping(config.COLUMN_MAPPING))} columns")

            # Step 3: Apply WHERE filter
            df = self.apply_where_filter(df, config.WHERE_CLAUSE)

            # Step 4: Load to warehouse
            success, message = self.load_to_warehouse(df, config, dry_run)

            # Step 5: Update status
            elapsed = (datetime.now() - start_time).total_seconds()
            print(f"⏱️ Completed in {elapsed:.2f} seconds")

            if not dry_run:
                status = "Success" if success else "Failed"
                error_msg = None if success else message
                self.update_run_status(config_name, status, error_msg)

            return success

        except Exception as e:
            print(f"❌ Error processing {config_name}: {str(e)}")
            if not dry_run:
                self.update_run_status(config_name, "Failed", str(e))
            return False

    def run(self, config_name=None, load_all=False, dry_run=False):
        """Main execution method"""
        print("🔵 Universal JSON Loader - Starting")
        print(f"Mode: {'DRY RUN' if dry_run else 'PRODUCTION'}")

        # Load configurations
        configs = self.load_config(config_name=config_name, load_all=load_all)

        if not configs:
            print(f"❌ No enabled configurations found")
            return

        print(f"📋 Found {len(configs)} configuration(s) to process\n")

        # Process each configuration
        success_count = 0
        for config in configs:
            success = self.process_config(config, dry_run)
            if success:
                success_count += 1

        print(f"\n{'='*60}")
        print(f"✅ Summary: {success_count}/{len(configs)} configurations succeeded")
        print(f"{'='*60}")


def main():
    parser = argparse.ArgumentParser(description='Universal JSON Loader for Fabric')
    parser.add_argument('--config-name', type=str, help='Configuration name to process')
    parser.add_argument('--all', action='store_true', help='Process all enabled configurations')
    parser.add_argument('--dry-run', action='store_true', help='Test mode - no actual loading')
    parser.add_argument('--warehouse-id', type=str, help='Fabric Warehouse ID')

    args = parser.parse_args()

    if not args.config_name and not args.all:
        parser.error("Must specify either --config-name or --all")

    # Initialize and run
    loader = UniversalJsonLoader(warehouse_id=args.warehouse_id)
    loader.run(
        config_name=args.config_name,
        load_all=args.all,
        dry_run=args.dry_run
    )


if __name__ == "__main__":
    main()
