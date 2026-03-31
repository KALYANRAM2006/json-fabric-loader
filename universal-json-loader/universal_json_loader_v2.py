"""
Universal JSON Loader v2 - Config File Based
==============================================
Reads configurations from a JSON file instead of database table.
Much simpler to manage and version control friendly!

Usage:
    # Load specific configuration
    python universal_json_loader_v2.py --config-name "test_queue_data"

    # Load all enabled configurations
    python universal_json_loader_v2.py --all

    # Test mode (no actual loading)
    python universal_json_loader_v2.py --config-name "test_queue_data" --dry-run
"""

import json
import argparse
from datetime import datetime
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *


class ConfigFileLoader:
    """Load and validate configurations from JSON file"""

    def __init__(self, config_file='loader_configs.json'):
        self.config_file = config_file
        self.configs = self._load_configs()

    def _load_configs(self):
        """Load configurations from JSON file"""
        try:
            # Try to read from Lakehouse Files first
            config_path = f"Files/configs/{self.config_file}"
            with open(config_path, 'r') as f:
                data = json.load(f)
            return data['configurations']
        except FileNotFoundError:
            # Fallback to local file
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                return data['configurations']
            except FileNotFoundError:
                print(f"❌ Config file not found: {self.config_file}")
                return []

    def get_config(self, config_name):
        """Get a specific configuration by name"""
        for config in self.configs:
            if config['config_name'] == config_name and config.get('enabled', True):
                return config
        return None

    def get_all_enabled(self):
        """Get all enabled configurations"""
        return [c for c in self.configs if c.get('enabled', True)]


class UniversalJsonLoaderV2:
    """Config file based JSON loader for Fabric"""

    def __init__(self, config_file='loader_configs.json'):
        self.spark = SparkSession.builder.getOrCreate()
        self.config_loader = ConfigFileLoader(config_file)

    def read_json_source(self, config):
        """Read JSON from source based on configuration"""
        source = config['source']
        source_path = source['path']
        multiline = source.get('multiline', True)

        print(f"📖 Reading JSON from: {source_path}")

        # Read JSON
        df = self.spark.read \
            .option("multiline", str(multiline).lower()) \
            .json(source_path)

        # If root is an array, explode it
        if source.get('is_array', True):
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

        select_exprs = []

        for col_map in column_mapping:
            json_path = col_map.get('json_path', '')
            column_name = col_map.get('column_name', '')
            data_type = col_map.get('data_type', 'STRING')

            # Handle nested JSON paths ($.user.id -> user.id)
            if json_path.startswith('$.'):
                json_path = json_path[2:]

            # Handle array extraction [*]
            if '[*]' in json_path:
                field_path = json_path.replace('[*]', '')
                expr = f"`{field_path}`"
            elif '.' in json_path:
                parts = json_path.split('.')
                expr = '.'.join([f"`{p}`" for p in parts])
            else:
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
        target = config['target']
        load_strategy = config['load_strategy']

        target_schema = target.get('schema', 'dbo')
        target_table = target['table']
        load_mode = load_strategy.get('mode', 'overwrite').lower()
        full_table_name = f"`{target_schema}`.`{target_table}`"

        if dry_run:
            print(f"🧪 DRY RUN - Would load {df.count()} rows to {full_table_name}")
            print("Preview of data:")
            df.show(5, truncate=False)
            return True, "Dry run completed"

        print(f"💾 Loading to {full_table_name} (mode: {load_mode})")

        try:
            if load_mode == 'merge':
                merge_keys = load_strategy.get('merge_keys', [])
                if isinstance(merge_keys, str):
                    merge_keys = [k.strip() for k in merge_keys.split(',')]
                self._merge_data(df, target_schema, target_table, merge_keys)
            else:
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

    def process_config(self, config, dry_run=False):
        """Process a single configuration"""
        config_name = config['config_name']
        print(f"\n{'='*60}")
        print(f"🚀 Processing: {config_name}")
        print(f"{'='*60}")

        start_time = datetime.now()

        try:
            # Step 1: Read JSON source
            df = self.read_json_source(config)
            print(f"✓ Read {df.count()} records")

            # Step 2: Apply column mapping
            df = self.apply_column_mapping(df, config.get('column_mapping', []))
            print(f"✓ Applied column mapping: {len(config.get('column_mapping', []))} columns")

            # Step 3: Apply WHERE filter
            transformations = config.get('transformations', {})
            where_clause = transformations.get('where_clause') if transformations else None
            df = self.apply_where_filter(df, where_clause)

            # Step 4: Load to warehouse
            success, message = self.load_to_warehouse(df, config, dry_run)

            # Step 5: Summary
            elapsed = (datetime.now() - start_time).total_seconds()
            print(f"⏱️ Completed in {elapsed:.2f} seconds")

            return success

        except Exception as e:
            print(f"❌ Error processing {config_name}: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    def run(self, config_name=None, load_all=False, dry_run=False):
        """Main execution method"""
        print("🔵 Universal JSON Loader v2 - Starting")
        print(f"Mode: {'DRY RUN' if dry_run else 'PRODUCTION'}")

        # Load configurations
        if load_all:
            configs = self.config_loader.get_all_enabled()
        else:
            config = self.config_loader.get_config(config_name)
            configs = [config] if config else []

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
    parser = argparse.ArgumentParser(description='Universal JSON Loader v2 for Fabric')
    parser.add_argument('--config-name', type=str, help='Configuration name to process')
    parser.add_argument('--all', action='store_true', help='Process all enabled configurations')
    parser.add_argument('--dry-run', action='store_true', help='Test mode - no actual loading')
    parser.add_argument('--config-file', type=str, default='loader_configs.json',
                       help='Path to config file (default: loader_configs.json)')

    args = parser.parse_args()

    if not args.config_name and not args.all:
        parser.error("Must specify either --config-name or --all")

    # Initialize and run
    loader = UniversalJsonLoaderV2(config_file=args.config_file)
    loader.run(
        config_name=args.config_name,
        load_all=args.all,
        dry_run=args.dry_run
    )


if __name__ == "__main__":
    main()
