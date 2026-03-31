# ============================================================================
# Universal JSON Loader V3 - Enhanced Version with Execution Logging (FIXED)
# ============================================================================
# This version logs all execution details to Config.json_loader_execution_log
# Includes success/failure tracking, timing, row counts, and error details
# FIXED: Proper SQL string escaping to avoid syntax errors
# ============================================================================

# CELL 6 - ENHANCED VERSION WITH EXECUTION LOGGING
# ============================================================================

import uuid
import traceback as tb
from datetime import datetime

# Generate unique execution ID for this notebook run
execution_id = str(uuid.uuid4())
print(f"🆔 Execution ID: {execution_id}")
print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Get environment details
try:
    notebook_name = mssparkutils.runtime.context.get('notebookname', 'Unknown')
    workspace_id = spark.conf.get("spark.microsoft.fabric.workspace.id", "Unknown")
    lakehouse_id = spark.conf.get("spark.microsoft.fabric.lakehouse.id", "Unknown")
    user_name = spark.conf.get("spark.microsoft.fabric.user.name", "Unknown")
    spark_version = spark.version
except:
    notebook_name = "Unknown"
    workspace_id = "Unknown"
    lakehouse_id = "Unknown"
    user_name = "Unknown"
    spark_version = spark.version

print(f"📓 Notebook: {notebook_name}")
print(f"👤 User: {user_name}")
print(f"⚡ Spark: {spark_version}")

# Helper function to escape SQL strings
def escape_sql_string(s):
    """Escape single quotes for SQL and handle None values"""
    if s is None or s == '':
        return 'NULL'
    # Replace single quotes with two single quotes for SQL escaping
    escaped = str(s).replace("'", "''")
    return f"'{escaped}'"

# Helper function to get next log_id
def get_next_log_id():
    try:
        result = spark.sql("SELECT COALESCE(MAX(log_id), 0) + 1 as next_id FROM Config.json_loader_execution_log").first()
        return result['next_id']
    except:
        return 1

# Helper function to log execution details
def log_execution(log_data):
    """
    Insert execution log entry into Config.json_loader_execution_log table
    """
    try:
        log_id = get_next_log_id()

        # Safely escape all string fields
        config_name = escape_sql_string(log_data.get('config_name', ''))
        status = escape_sql_string(log_data.get('status', 'UNKNOWN'))
        error_stage = escape_sql_string(log_data.get('error_stage'))
        error_message = escape_sql_string(log_data.get('error_message'))
        error_traceback = escape_sql_string(log_data.get('error_traceback'))
        source_path = escape_sql_string(log_data.get('source_path'))
        file_pattern = escape_sql_string(log_data.get('file_pattern'))
        target_schema = escape_sql_string(log_data.get('target_schema'))
        target_table = escape_sql_string(log_data.get('target_table'))
        full_table_name = escape_sql_string(log_data.get('full_table_name'))
        load_mode = escape_sql_string(log_data.get('load_mode'))
        merge_keys = escape_sql_string(log_data.get('merge_keys'))
        where_clause = escape_sql_string(log_data.get('where_clause'))

        # Build INSERT statement with all fields
        insert_sql = f"""
        INSERT INTO Config.json_loader_execution_log
        SELECT
            {log_id} as log_id,
            '{execution_id}' as execution_id,
            {log_data.get('config_id') if log_data.get('config_id') else 'NULL'} as config_id,
            {config_name} as config_name,
            CAST('{log_data.get('execution_start_time')}' AS TIMESTAMP) as execution_start_time,
            CAST('{log_data.get('execution_end_time')}' AS TIMESTAMP) as execution_end_time,
            {log_data.get('duration_seconds', 0)} as duration_seconds,
            {status} as status,
            {error_stage} as error_stage,
            {error_message} as error_message,
            {error_traceback} as error_traceback,
            {source_path} as source_path,
            {file_pattern} as file_pattern,
            {log_data.get('files_processed') if log_data.get('files_processed') else 'NULL'} as files_processed,
            {target_schema} as target_schema,
            {target_table} as target_table,
            {full_table_name} as full_table_name,
            {load_mode} as load_mode,
            {merge_keys} as merge_keys,
            {log_data.get('rows_read') if log_data.get('rows_read') is not None else 'NULL'} as rows_read,
            {log_data.get('rows_after_mapping') if log_data.get('rows_after_mapping') is not None else 'NULL'} as rows_after_mapping,
            {log_data.get('rows_after_filter') if log_data.get('rows_after_filter') is not None else 'NULL'} as rows_after_filter,
            {log_data.get('rows_loaded') if log_data.get('rows_loaded') is not None else 'NULL'} as rows_loaded,
            {log_data.get('columns_mapped') if log_data.get('columns_mapped') is not None else 'NULL'} as columns_mapped,
            {where_clause} as where_clause,
            {str(log_data.get('dry_run', False)).lower()} as dry_run,
            {str(log_data.get('load_all_mode', False)).lower()} as load_all_mode,
            '{notebook_name}' as notebook_name,
            '{workspace_id}' as workspace_id,
            '{lakehouse_id}' as lakehouse_id,
            '{user_name}' as user_name,
            '{spark_version}' as spark_version,
            CAST('{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}' AS TIMESTAMP) as created_date,
            '{user_name}' as created_by
        LIMIT 1
        """

        spark.sql(insert_sql)

    except Exception as log_error:
        print(f"⚠️  Failed to write to execution log: {str(log_error)}")
        # Don't fail the main process if logging fails

# Process each configuration with enhanced error handling and logging
success_results = []
failed_results = []
skipped_results = []

for idx, config in enumerate(configs, 1):
    config_name = config.get('config_name', f'UNNAMED_CONFIG_{idx}')
    config_id = config.get('config_id', None)

    print(f"\n{'='*80}")
    print(f"🚀 Processing {idx}/{len(configs)}: {config_name}")
    print(f"{'='*80}")

    # Initialize log data
    log_data = {
        'config_id': config_id,
        'config_name': config_name,
        'execution_start_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'dry_run': dry_run,
        'load_all_mode': load_all,
        'rows_read': None,
        'rows_after_mapping': None,
        'rows_after_filter': None,
        'rows_loaded': None
    }

    try:
        start_time = datetime.now()

        # Extract source and target details
        source = config.get('source', {})
        target = config.get('target', {})
        load_strategy = config.get('load_strategy', {})

        log_data['source_path'] = source.get('path', '')
        log_data['file_pattern'] = source.get('file_pattern', '')
        log_data['target_schema'] = target.get('schema', 'dbo')
        log_data['target_table'] = target.get('table', '')
        log_data['load_mode'] = load_strategy.get('mode', 'overwrite')

        # Handle merge_keys safely - could be None, string, or list
        merge_keys = load_strategy.get('merge_keys', []) or []
        if isinstance(merge_keys, str):
            log_data['merge_keys'] = merge_keys
        else:
            log_data['merge_keys'] = ','.join(merge_keys) if merge_keys else ''

        log_data['columns_mapped'] = len(config.get('column_mapping', []))

        transformations = config.get('transformations', {})
        where_clause = transformations.get('where_clause') if transformations else None
        log_data['where_clause'] = where_clause

        # Step 1: Read JSON with error handling
        try:
            df = read_json_source(config)
            initial_count = df.count()
            log_data['rows_read'] = initial_count
            print(f"✓ Read {initial_count:,} records")
        except Exception as read_error:
            error_msg = f"Failed to read JSON source: {str(read_error)}"
            error_traceback = tb.format_exc()
            print(f"❌ {error_msg}")

            log_data.update({
                'execution_end_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'duration_seconds': (datetime.now() - start_time).total_seconds(),
                'status': 'FAILED',
                'error_stage': 'Reading JSON',
                'error_message': str(read_error),
                'error_traceback': error_traceback
            })
            log_execution(log_data)

            failed_results.append({
                'config_name': config_name,
                'error_stage': 'Reading JSON',
                'error_message': str(read_error),
                'elapsed_time': (datetime.now() - start_time).total_seconds()
            })
            print(f"⏭️  Skipping to next configuration...")
            continue

        # Step 2: Apply column mapping with error handling
        try:
            df = apply_column_mapping(df, config.get('column_mapping', []))
            final_count = df.count()
            log_data['rows_after_mapping'] = final_count
            col_count = len(config.get('column_mapping', []))
            print(f"✓ Mapped {col_count} columns")
            print(f"✓ Result: {final_count:,} rows (after array explosion)")
        except Exception as mapping_error:
            error_msg = f"Failed to apply column mapping: {str(mapping_error)}"
            error_traceback = tb.format_exc()
            print(f"❌ {error_msg}")

            log_data.update({
                'execution_end_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'duration_seconds': (datetime.now() - start_time).total_seconds(),
                'status': 'FAILED',
                'error_stage': 'Column Mapping',
                'error_message': str(mapping_error),
                'error_traceback': error_traceback
            })
            log_execution(log_data)

            failed_results.append({
                'config_name': config_name,
                'error_stage': 'Column Mapping',
                'error_message': str(mapping_error),
                'elapsed_time': (datetime.now() - start_time).total_seconds()
            })
            print(f"⏭️  Skipping to next configuration...")
            continue

        # Step 3: Apply filter with error handling
        try:
            if where_clause:
                df = df.filter(where_clause)
                filtered_count = df.count()
                log_data['rows_after_filter'] = filtered_count
                print(f"✓ Applied filter: {filtered_count:,} records")
            else:
                log_data['rows_after_filter'] = log_data['rows_after_mapping']
        except Exception as filter_error:
            error_msg = f"Failed to apply filter: {str(filter_error)}"
            print(f"⚠️  {error_msg}")
            print(f"   Continuing without filter...")
            log_data['rows_after_filter'] = log_data['rows_after_mapping']

        # Step 4: Load to target table with error handling
        try:
            target_schema = target.get('schema', 'dbo')
            target_table = target['table']
            load_mode = load_strategy.get('mode', 'overwrite').lower()
            full_table = f"{target_schema}.{target_table}"
            log_data['full_table_name'] = full_table

            if dry_run:
                row_count = df.count()
                print(f"🧪 DRY RUN - Would load {row_count:,} rows to {full_table}")
                print(f"\n📊 Schema:")
                df.printSchema()
                print(f"\n📋 Preview of data (first 10 rows):")
                df.show(10, truncate=False)
                print(f"\n💡 To actually load data, set dry_run = False")

                log_data.update({
                    'execution_end_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'duration_seconds': (datetime.now() - start_time).total_seconds(),
                    'status': 'DRY_RUN',
                    'rows_loaded': row_count
                })
                log_execution(log_data)

                success_results.append({
                    'config_name': config_name,
                    'target_table': full_table,
                    'rows_processed': row_count,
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
                print(f"✅ Loaded {row_count:,} rows")

                log_data.update({
                    'execution_end_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'duration_seconds': (datetime.now() - start_time).total_seconds(),
                    'status': 'SUCCESS',
                    'rows_loaded': row_count
                })
                log_execution(log_data)

                success_results.append({
                    'config_name': config_name,
                    'target_table': full_table,
                    'rows_processed': row_count,
                    'load_mode': load_mode,
                    'elapsed_time': (datetime.now() - start_time).total_seconds()
                })

        except Exception as load_error:
            error_msg = f"Failed to load data to table: {str(load_error)}"
            error_traceback = tb.format_exc()
            print(f"❌ {error_msg}")

            log_data.update({
                'execution_end_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'duration_seconds': (datetime.now() - start_time).total_seconds(),
                'status': 'FAILED',
                'error_stage': 'Loading to Table',
                'error_message': str(load_error),
                'error_traceback': error_traceback
            })
            log_execution(log_data)

            failed_results.append({
                'config_name': config_name,
                'error_stage': 'Loading to Table',
                'error_message': str(load_error),
                'elapsed_time': (datetime.now() - start_time).total_seconds()
            })
            print(f"⏭️  Skipping to next configuration...")
            continue

        elapsed = (datetime.now() - start_time).total_seconds()
        print(f"⏱️  Completed in {elapsed:.2f}s")

    except Exception as e:
        # Catch any other unexpected errors
        error_msg = str(e)
        error_traceback = tb.format_exc()
        print(f"❌ Unexpected Error: {error_msg}")
        print(error_traceback)

        log_data.update({
            'execution_end_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'duration_seconds': (datetime.now() - start_time).total_seconds(),
            'status': 'FAILED',
            'error_stage': 'Unexpected',
            'error_message': error_msg,
            'error_traceback': error_traceback
        })
        log_execution(log_data)

        failed_results.append({
            'config_name': config_name,
            'error_stage': 'Unexpected',
            'error_message': error_msg,
            'elapsed_time': (datetime.now() - start_time).total_seconds()
        })
        print(f"⏭️  Continuing with next configuration...")
        continue

# ============================================================================
# Final Summary Report
# ============================================================================
print(f"\n{'='*80}")
print(f"📊 EXECUTION SUMMARY")
print(f"{'='*80}")
print(f"🆔 Execution ID: {execution_id}")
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

# Summary Table from Log Table
try:
    print(f"\n📊 EXECUTION LOG (from database):")
    log_df = spark.sql(f"""
        SELECT
            config_name,
            status,
            CONCAT(target_schema, '.', target_table) as target_table,
            rows_loaded,
            ROUND(duration_seconds, 2) as duration_sec,
            SUBSTRING(error_message, 1, 100) as error_summary
        FROM Config.json_loader_execution_log
        WHERE execution_id = '{execution_id}'
        ORDER BY execution_start_time
    """)
    log_df.show(len(configs), truncate=False)

except Exception as summary_error:
    print(f"\n⚠️  Could not retrieve execution log from database: {summary_error}")

# Display link to view full execution details
print(f"\n💡 To view complete execution details, run:")
print(f"   SELECT * FROM Config.json_loader_execution_log WHERE execution_id = '{execution_id}'")

print(f"\n{'='*80}")
if len(failed_results) == 0:
    print(f"🎉 ALL CONFIGURATIONS PROCESSED SUCCESSFULLY!")
elif len(success_results) > 0:
    print(f"⚠️  SOME CONFIGURATIONS FAILED - Review errors above")
else:
    print(f"💥 ALL CONFIGURATIONS FAILED - Review errors above")
print(f"{'='*80}\n")
