# ============================================================================
# Universal JSON Loader V3 - Enhanced Error Handling Version
# ============================================================================
# This version continues processing all configs even when individual configs fail
# Provides detailed error reporting and success/failure summary

# Copy these cells to replace Cell 6 in your V3 notebook
# ============================================================================

# CELL 6 - ENHANCED VERSION WITH BETTER ERROR HANDLING
# ============================================================================

# Process each configuration with enhanced error handling
success_results = []
failed_results = []
skipped_results = []

for idx, config in enumerate(configs, 1):
    config_name = config.get('config_name', f'UNNAMED_CONFIG_{idx}')

    print(f"\n{'='*80}")
    print(f"🚀 Processing {idx}/{len(configs)}: {config_name}")
    print(f"{'='*80}")

    try:
        start_time = datetime.now()

        # Step 1: Read JSON with error handling
        try:
            df = read_json_source(config)
            initial_count = df.count()
            print(f"✓ Read {initial_count} records")
        except Exception as read_error:
            error_msg = f"Failed to read JSON source: {str(read_error)}"
            print(f"❌ {error_msg}")
            failed_results.append({
                'config_name': config_name,
                'error_stage': 'Reading JSON',
                'error_message': str(read_error),
                'elapsed_time': (datetime.now() - start_time).total_seconds()
            })
            print(f"⏭️  Skipping to next configuration...")
            continue  # Skip to next config

        # Step 2: Apply column mapping with error handling
        try:
            df = apply_column_mapping(df, config.get('column_mapping', []))
            final_count = df.count()
            col_count = len(config.get('column_mapping', []))
            print(f"✓ Mapped {col_count} columns")
            print(f"✓ Result: {final_count} rows (after array explosion)")
        except Exception as mapping_error:
            error_msg = f"Failed to apply column mapping: {str(mapping_error)}"
            print(f"❌ {error_msg}")
            failed_results.append({
                'config_name': config_name,
                'error_stage': 'Column Mapping',
                'error_message': str(mapping_error),
                'elapsed_time': (datetime.now() - start_time).total_seconds()
            })
            print(f"⏭️  Skipping to next configuration...")
            continue  # Skip to next config

        # Step 3: Apply filter with error handling
        try:
            transformations = config.get('transformations', {})
            where_clause = transformations.get('where_clause') if transformations else None
            if where_clause:
                df = df.filter(where_clause)
                filtered_count = df.count()
                print(f"✓ Applied filter: {filtered_count} records")
        except Exception as filter_error:
            error_msg = f"Failed to apply filter: {str(filter_error)}"
            print(f"⚠️  {error_msg}")
            print(f"   Continuing without filter...")
            # Don't fail the whole config for filter errors, just continue without it

        # Step 4: Load to target table with error handling
        try:
            target = config['target']
            load_strategy = config['load_strategy']

            target_schema = target.get('schema', 'dbo')
            target_table = target['table']
            load_mode = load_strategy.get('mode', 'overwrite').lower()
            full_table = f"{target_schema}.{target_table}"

            if dry_run:
                print(f"🧪 DRY RUN - Would load {df.count()} rows to {full_table}")
                print(f"\n📊 Schema:")
                df.printSchema()
                print(f"\n📋 Preview of data (first 10 rows):")
                df.show(10, truncate=False)
                print(f"\n💡 To actually load data, set dry_run = False")

                success_results.append({
                    'config_name': config_name,
                    'target_table': full_table,
                    'rows_processed': df.count(),
                    'load_mode': 'DRY_RUN',
                    'elapsed_time': (datetime.now() - start_time).total_seconds()
                })
            else:
                print(f"💾 Loading to {full_table} (mode: {load_mode})")

                if load_mode == 'merge':
                    merge_keys = load_strategy.get('merge_keys', [])
                    if isinstance(merge_keys, str):
                        merge_keys = [k.strip() for k in merge_keys.split(',')]
                    merge_data(df, target_schema, target_table, merge_keys)
                else:
                    _, df = create_table_if_not_exists(df, target_schema, target_table)
                    mode = 'overwrite' if load_mode == 'overwrite' else 'append'
                    df.write.format("delta").mode(mode).saveAsTable(full_table)

                row_count = df.count()
                print(f"✅ Loaded {row_count} rows")

                success_results.append({
                    'config_name': config_name,
                    'target_table': full_table,
                    'rows_processed': row_count,
                    'load_mode': load_mode,
                    'elapsed_time': (datetime.now() - start_time).total_seconds()
                })

        except Exception as load_error:
            error_msg = f"Failed to load data to table: {str(load_error)}"
            print(f"❌ {error_msg}")
            failed_results.append({
                'config_name': config_name,
                'error_stage': 'Loading to Table',
                'error_message': str(load_error),
                'elapsed_time': (datetime.now() - start_time).total_seconds()
            })
            print(f"⏭️  Skipping to next configuration...")
            continue  # Skip to next config

        elapsed = (datetime.now() - start_time).total_seconds()
        print(f"⏱️  Completed in {elapsed:.2f}s")

    except Exception as e:
        # Catch any other unexpected errors
        error_msg = str(e)
        print(f"❌ Unexpected Error: {error_msg}")
        import traceback
        traceback.print_exc()

        failed_results.append({
            'config_name': config_name,
            'error_stage': 'Unexpected',
            'error_message': error_msg,
            'elapsed_time': (datetime.now() - start_time).total_seconds()
        })
        print(f"⏭️  Continuing with next configuration...")
        continue  # Always continue to next config

# ============================================================================
# Final Summary Report
# ============================================================================
print(f"\n{'='*80}")
print(f"📊 EXECUTION SUMMARY")
print(f"{'='*80}")
print(f"✅ Successful: {len(success_results)}")
print(f"❌ Failed:     {len(failed_results)}")
print(f"⏭️  Skipped:    {len(skipped_results)}")
print(f"📋 Total:      {len(configs)}")
print(f"{'='*80}")

# Success Details
if success_results:
    print(f"\n✅ SUCCESSFUL CONFIGURATIONS:")
    for result in success_results:
        print(f"   • {result['config_name']}")
        print(f"     └─ Target: {result['target_table']}")
        print(f"     └─ Rows: {result['rows_processed']:,}")
        print(f"     └─ Mode: {result['load_mode']}")
        print(f"     └─ Time: {result['elapsed_time']:.2f}s")

# Failure Details
if failed_results:
    print(f"\n❌ FAILED CONFIGURATIONS:")
    for result in failed_results:
        print(f"   • {result['config_name']}")
        print(f"     └─ Failed at: {result['error_stage']}")
        print(f"     └─ Error: {result['error_message'][:200]}")
        print(f"     └─ Time: {result['elapsed_time']:.2f}s")

# Summary Table (if spark is available)
try:
    # Create summary DataFrame
    summary_data = []

    for result in success_results:
        summary_data.append({
            'Config Name': result['config_name'],
            'Status': '✅ SUCCESS',
            'Target Table': result['target_table'],
            'Rows': result['rows_processed'],
            'Time (s)': round(result['elapsed_time'], 2),
            'Error': None
        })

    for result in failed_results:
        summary_data.append({
            'Config Name': result['config_name'],
            'Status': '❌ FAILED',
            'Target Table': None,
            'Rows': 0,
            'Time (s)': round(result['elapsed_time'], 2),
            'Error': result['error_message'][:100]
        })

    if summary_data:
        from pyspark.sql import Row
        summary_df = spark.createDataFrame([Row(**d) for d in summary_data])

        print(f"\n📊 SUMMARY TABLE:")
        summary_df.show(len(summary_data), truncate=False)

        # Optionally save summary to a table
        # summary_df.write.format("delta").mode("append").saveAsTable("config.loader_execution_log")

except Exception as summary_error:
    print(f"\n⚠️  Could not create summary table: {summary_error}")

print(f"\n{'='*80}")
if len(failed_results) == 0:
    print(f"🎉 ALL CONFIGURATIONS PROCESSED SUCCESSFULLY!")
elif len(success_results) > 0:
    print(f"⚠️  SOME CONFIGURATIONS FAILED - Review errors above")
else:
    print(f"💥 ALL CONFIGURATIONS FAILED - Review errors above")
print(f"{'='*80}\n")
