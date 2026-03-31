"""
Notebook Generator Service
Builds Fabric-compatible .ipynb (PySpark) notebooks dynamically
"""

import json
import base64
import logging
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)

# Spark type to cast-expression map
SPARK_CAST_MAP = {
    'StringType': None,  # No cast needed, default
    'IntegerType': 'IntegerType()',
    'LongType': 'LongType()',
    'DoubleType': 'DoubleType()',
    'BooleanType': 'BooleanType()',
    'DateType': 'DateType()',
    'TimestampType': 'TimestampType()',
    'DecimalType': 'DecimalType(18,6)',
}

# Map Fabric/T-SQL types → Spark SQL DDL types (used in CREATE TABLE via spark.sql)
FABRIC_TO_SPARK_DDL = {
    'VARCHAR(4000)': 'STRING',
    'NVARCHAR(4000)': 'STRING',
    'INT': 'INT',
    'BIGINT': 'BIGINT',
    'DECIMAL(18,6)': 'DECIMAL(18,6)',
    'BIT': 'BOOLEAN',
    'DATE': 'DATE',
    'DATETIME2': 'TIMESTAMP',
}


def _fabric_to_spark_ddl(fabric_type: str) -> str:
    """Convert a Fabric/T-SQL type to its Spark SQL DDL equivalent.
    Also handles ARRAY/STRUCT types that Fabric Warehouse does not support."""
    upper = fabric_type.upper().strip()
    # Fabric Warehouse does NOT support ARRAY, STRUCT, MAP — force to STRING
    if upper.startswith('ARRAY') or upper.startswith('STRUCT') or upper.startswith('MAP'):
        return 'STRING'
    return FABRIC_TO_SPARK_DDL.get(fabric_type, 'STRING')


class NotebookGenerator:
    """Generates Fabric PySpark notebooks from user column selections"""

    def generate_cells(self, source_path, source_type, target_schema, target_table,
                       load_mode, merge_keys, selected_columns, multiline=True, is_array=False):
        """Generate the PySpark code cells (list of {title, code} dicts)"""
        cells = []

        # Cell 1: Parameters
        cells.append({
            'title': 'Parameters',
            'code': self._cell_parameters(source_path, source_type, target_schema,
                                          target_table, load_mode)
        })

        # Cell 2: Read JSON
        cells.append({
            'title': 'Read JSON Source',
            'code': self._cell_read_json(source_type, multiline, is_array)
        })

        # Cell 2b: Pandas Preview (quick-look for debugging small files)
        cells.append({
            'title': 'Pandas Quick Preview (Optional)',
            'code': self._cell_pandas_preview(selected_columns)
        })

        # Cell 3: Select & Flatten
        cells.append({
            'title': 'Select and Flatten Columns',
            'code': self._cell_select_columns(selected_columns)
        })

        # Cell 4: Cast Types + ARRAY/STRUCT → STRING conversion
        # Always generate this cell — Fabric Warehouse does NOT support ARRAY/STRUCT types.
        # Even if all explicit types are StringType, JSON sources often have implicit ARRAY columns
        # that must be flattened to STRING before writing.
        cells.append({
            'title': 'Cast Data Types & Flatten Complex Types',
            'code': self._cell_cast_types(selected_columns)
        })

        # Cell 5: Create Table / Schema Evolution
        cells.append({
            'title': 'Create or Evolve Warehouse Table',
            'code': self._cell_create_or_alter_table(target_schema, target_table, selected_columns)
        })

        # Cell 6: Write to Warehouse
        if load_mode == 'merge':
            cells.append({
                'title': 'Merge into Fabric Warehouse',
                'code': self._cell_merge_write(target_schema, target_table, merge_keys, selected_columns)
            })
        else:
            cells.append({
                'title': 'Write to Fabric Warehouse',
                'code': self._cell_write(target_schema, target_table, load_mode)
            })

        # Cell 7: Summary & Verification Log
        cells.append({
            'title': 'Summary and Verification',
            'code': self._cell_summary_log(source_path, target_schema, target_table, load_mode, selected_columns)
        })

        return cells

    def generate(self, source_path, source_type, target_schema, target_table,
                 load_mode, merge_keys, selected_columns, notebook_name='json_loader',
                 multiline=True, is_array=False,
                 lakehouse_id='', lakehouse_name='', workspace_id='',
                 override_cells=None):
        """Generate a full .ipynb notebook dict.
        
        If override_cells is provided (list of {title, code} dicts), those are used
        instead of regenerating cells from scratch.  This is how healed/edited cells
        get deployed.
        """
        if override_cells and len(override_cells) > 0:
            cells = override_cells
        else:
            cells = self.generate_cells(
                source_path, source_type, target_schema, target_table,
                load_mode, merge_keys, selected_columns, multiline, is_array
            )

        # Build lakehouse metadata — required for relative paths (Files/...) to work
        lakehouse_meta = {}
        if lakehouse_id:
            lakehouse_meta = {
                'default_lakehouse': lakehouse_id,
                'default_lakehouse_name': lakehouse_name or '',
                'default_lakehouse_workspace_id': workspace_id or '',
                'known_lakehouses': [
                    {'id': lakehouse_id}
                ]
            }

        notebook = {
            'nbformat': 4,
            'nbformat_minor': 5,
            'metadata': {
                'kernelspec': {
                    'display_name': 'Synapse PySpark',
                    'name': 'synapse_pyspark'
                },
                'language_info': {
                    'name': 'python',
                    'version': '3.10'
                },
                'trident': {
                    'lakehouse': lakehouse_meta
                },
                'notebook_name': notebook_name,
                'generated_by': 'JSON-to-Fabric Pipeline Builder',
                'generated_at': datetime.utcnow().isoformat() + 'Z'
            },
            'cells': []
        }

        # Add header markdown cell
        notebook['cells'].append({
            'cell_type': 'markdown',
            'metadata': {},
            'source': [
                f'# {notebook_name}\n',
                f'**Generated:** {datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}  \n',
                f'**Source:** `{source_path}`  \n',
                f'**Target:** `{target_schema}.{target_table}`  \n',
                f'**Load Mode:** {load_mode}  \n',
                '---\n',
                '*Auto-generated by JSON-to-Fabric Pipeline Builder*'
            ]
        })

        # Add code cells
        for cell_data in cells:
            # Add markdown header for each section
            notebook['cells'].append({
                'cell_type': 'markdown',
                'metadata': {},
                'source': [f'## {cell_data["title"]}']
            })
            # Preserve newlines in source — ipynb format requires \n at end of each line except last
            raw_lines = cell_data['code'].split('\n')
            source_lines = [line + '\n' for line in raw_lines[:-1]]
            if raw_lines[-1]:  # last line without trailing newline
                source_lines.append(raw_lines[-1])
            notebook['cells'].append({
                'cell_type': 'code',
                'metadata': {
                    'tags': ['parameters'] if cell_data['title'] == 'Parameters' else []
                },
                'source': source_lines,
                'outputs': [],
                'execution_count': None
            })

        return notebook

    def generate_fabric_definition(self, notebook_dict):
        """
        Convert a standard .ipynb dict into the Fabric notebook definition format.
        Fabric expects base64-encoded .py content in a specific structure.
        """
        # Extract all code cells into a single .py script
        py_lines = []
        py_lines.append('# Fabric Notebook source')
        py_lines.append(f'# Generated: {datetime.utcnow().isoformat()}Z')
        py_lines.append('')

        for cell in notebook_dict.get('cells', []):
            if cell['cell_type'] == 'markdown':
                for line in cell.get('source', []):
                    py_lines.append(f'# {line.rstrip()}')
                py_lines.append('')
            elif cell['cell_type'] == 'code':
                source = cell.get('source', [])
                if isinstance(source, list):
                    py_lines.extend([l.rstrip() for l in source])
                else:
                    py_lines.append(source.rstrip())
                py_lines.append('')

        py_content = '\n'.join(py_lines)

        # Also produce the ipynb content as base64
        ipynb_json = json.dumps(notebook_dict, indent=2)
        ipynb_b64 = base64.b64encode(ipynb_json.encode('utf-8')).decode('utf-8')

        return {
            'format': 'ipynb',
            'parts': [
                {
                    'path': 'notebook-content.ipynb',
                    'payload': ipynb_b64,
                    'payloadType': 'InlineBase64'
                }
            ]
        }

    # ---- Cell Generators ----

    def _cell_create_or_alter_table(self, target_schema, target_table, selected_columns):
        """Generate cell that creates the warehouse table if missing, or adds new columns if it exists."""
        # Build column definitions for CREATE TABLE using Spark SQL types (no square brackets)
        col_defs = []
        for c in selected_columns:
            alias = c.get('alias', c['name'])
            fabric_type = c.get('fabric_type', 'VARCHAR(4000)')
            spark_ddl_type = _fabric_to_spark_ddl(fabric_type)
            col_defs.append(f'    `{alias}` {spark_ddl_type}')

        create_cols_str = ',\n'.join(col_defs)
        # Column list for ALTER TABLE detection — also use Spark DDL types
        col_names = [c.get('alias', c['name']) for c in selected_columns]
        col_type_map_str = ', '.join([f'("{c.get("alias", c["name"])}", "{_fabric_to_spark_ddl(c.get("fabric_type", "VARCHAR(4000)"))}")' for c in selected_columns])

        return f'''# Ensure the target table exists in Fabric Data Warehouse
# If it doesn't exist → CREATE TABLE
# If it exists but is missing new columns → ALTER TABLE ADD COLUMN (schema evolution)

target_full = f"{{target_schema}}.{{target_table}}"

# Column definitions from our selected columns
requested_columns = [{col_type_map_str}]

# Check if table exists
try:
    existing_df = spark.sql(f"DESCRIBE TABLE {{target_full}}")
    existing_cols = set(row.col_name.lower() for row in existing_df.collect() if not row.col_name.startswith("#"))
    table_exists = True
    print(f"✅ Table {{target_full}} exists with {{len(existing_cols)}} columns")
except Exception:
    existing_cols = set()
    table_exists = False
    print(f"📋 Table {{target_full}} does not exist — will create it")

if not table_exists:
    # CREATE TABLE with all selected columns
    create_sql = f"""
    CREATE TABLE {{target_full}} (
{create_cols_str}
    )
    """
    spark.sql(create_sql)
    print(f"✅ Created table {{target_full}} with {{len(requested_columns)}} columns")
else:
    # Schema evolution: detect and add new columns
    new_cols = [(name, dtype) for name, dtype in requested_columns if name.lower() not in existing_cols]
    if new_cols:
        for col_name, col_type in new_cols:
            alter_sql = f"ALTER TABLE {{target_full}} ADD COLUMN `{{col_name}}` {{col_type}}"
            try:
                spark.sql(alter_sql)
                print(f"  ➕ Added column: {{col_name}} ({{col_type}})")
            except Exception as e:
                print(f"  ⚠️ Could not add {{col_name}}: {{e}}")
        print(f"✅ Schema evolution complete — added {{len(new_cols)}} new column(s)")
    else:
        print(f"✅ All {{len(requested_columns)}} columns already exist — no changes needed")'''

    def _cell_pandas_preview(self, selected_columns):
        col_list = [c.get('alias', c['name']) for c in selected_columns]
        col_str = ', '.join([f'"{c}"' for c in col_list])

        return '''# Quick Preview with Pandas (run on small files for debugging)
# This cell is OPTIONAL — skip for large datasets
import pandas as pd
import json

try:
    # Read a small sample via Spark → Pandas
    pdf = (df_raw
        .limit(100)
        .toPandas()
    )

    # Flatten nested JSON using json_normalize if needed
    if any(isinstance(v, (dict, list)) for v in pdf.iloc[0].values if v is not None):
        # Flatten nested structures
        records = pdf.to_dict(orient="records")
        pdf_flat = pd.json_normalize(records, sep="_")
        print(f"Flattened: {len(pdf_flat.columns)} columns from {len(pdf.columns)} original")
        display(pdf_flat.head(10))
    else:
        display(pdf.head(10))

    print(f"Preview: {len(pdf)} rows")
    print(f"Dtypes:\\n{pdf.dtypes}")
except Exception as e:
    print(f"Pandas preview skipped: {e}")
    print("This is expected for large datasets — use Spark cells below.")'''

    def _cell_parameters(self, source_path, source_type, target_schema, target_table, load_mode):
        return f'''# Pipeline Parameters (can be overridden from Fabric Pipeline)
source_path = "{source_path}"
target_schema = "{target_schema}"
target_table = "{target_table}"
load_mode = "{load_mode}"  # overwrite | append | merge

print(f"Source: {{source_path}}")
print(f"Target: {{target_schema}}.{{target_table}}")
print(f"Mode: {{load_mode}}")'''

    def _cell_read_json(self, source_type, multiline, is_array):
        opts = []
        if multiline:
            opts.append('    .option("multiline", "true")')
        if is_array:
            opts.append('    .option("mode", "PERMISSIVE")')

        opts_str = '\n'.join(opts)
        if opts_str:
            opts_str = '\n' + opts_str + '\n'

        return f'''# Read JSON from source
df_raw = (spark.read{opts_str}    .json(source_path)
)

print(f"Records loaded: {{df_raw.count()}}")
print(f"Columns: {{len(df_raw.columns)}}")
df_raw.printSchema()
df_raw.show(5, truncate=100)'''

    def _cell_select_columns(self, selected_columns):
        lines = ['from pyspark.sql.functions import col, explode_outer, to_date, to_timestamp', '']
        lines.append('# Select and flatten columns')
        lines.append('df_selected = df_raw.select(')

        for i, col_def in enumerate(selected_columns):
            json_path = col_def['path']
            alias = col_def.get('alias', col_def['name'])
            is_last = i == len(selected_columns) - 1
            comma = '' if is_last else ','

            # Handle nested paths
            if '.' in json_path:
                parts = json_path.split('.')
                col_expr = '.'.join(parts)
                lines.append(f'    col("{col_expr}").alias("{alias}"){comma}')
            else:
                if alias != json_path:
                    lines.append(f'    col("{json_path}").alias("{alias}"){comma}')
                else:
                    lines.append(f'    col("{json_path}"){comma}')

        lines.append(')')
        lines.append('')
        lines.append('print(f"Selected {len(df_selected.columns)} columns")')
        lines.append('df_selected.show(5, truncate=100)')

        return '\n'.join(lines)

    def _cell_cast_types(self, selected_columns):
        lines = ['from pyspark.sql.types import *', '']
        lines.append('from pyspark.sql.functions import concat_ws, col, flatten, to_json, coalesce, lit')
        lines.append('')
        lines.append('# ============================================================')
        lines.append('# CRITICAL: Fabric Warehouse does NOT support ARRAY / STRUCT')
        lines.append('# types. All complex types must be converted to STRING before')
        lines.append('# writing, otherwise the Warehouse SQL endpoint will error:')
        lines.append('#   "Columns of the specified data types are not supported"')
        lines.append('# ============================================================')
        lines.append('df_typed = df_selected')
        lines.append('converted_count = 0')
        lines.append('')
        lines.append('for field in df_typed.schema.fields:')
        lines.append('    if isinstance(field.dataType, ArrayType):')
        lines.append('        inner = field.dataType.elementType')
        lines.append('        if isinstance(inner, ArrayType):')
        lines.append('            # Nested array (e.g. ARRAY<ARRAY<STRING>>) - flatten first, then join')
        lines.append('            print(f"  Converting {field.name}: nested ARRAY -> STRING (flatten + join)")')
        lines.append('            df_typed = df_typed.withColumn(field.name, coalesce(concat_ws(",", flatten(col(field.name))), lit("")))')
        lines.append('        elif isinstance(inner, StructType):')
        lines.append('            # Array of structs - convert to JSON string')
        lines.append('            print(f"  Converting {field.name}: ARRAY<STRUCT> -> STRING (to_json)")')
        lines.append('            df_typed = df_typed.withColumn(field.name, coalesce(to_json(col(field.name)), lit("[]")))')
        lines.append('        else:')
        lines.append('            # Simple array (e.g. ARRAY<STRING>) - comma-separated')
        lines.append('            print(f"  Converting {field.name}: ARRAY -> STRING (comma-separated)")')
        lines.append('            df_typed = df_typed.withColumn(field.name, coalesce(concat_ws(",", col(field.name)), lit("")))')
        lines.append('        converted_count += 1')
        lines.append('    elif isinstance(field.dataType, StructType):')
        lines.append('        print(f"  Converting {field.name}: STRUCT -> STRING (to_json)")')
        lines.append('        df_typed = df_typed.withColumn(field.name, coalesce(to_json(col(field.name)), lit("{}")))')
        lines.append('        converted_count += 1')
        lines.append('    elif isinstance(field.dataType, MapType):')
        lines.append('        print(f"  Converting {field.name}: MAP -> STRING (to_json)")')
        lines.append('        df_typed = df_typed.withColumn(field.name, coalesce(to_json(col(field.name)), lit("{}")))')
        lines.append('        converted_count += 1')
        lines.append('')
        lines.append('if converted_count > 0:')
        lines.append('    print(f"Converted {converted_count} complex column(s) to STRING for Warehouse compatibility")')
        lines.append('else:')
        lines.append('    print("No complex types found - all columns already scalar")')
        lines.append('')

        for col_def in selected_columns:
            alias = col_def.get('alias', col_def['name'])
            spark_type = col_def.get('spark_type', 'StringType')
            cast_expr = SPARK_CAST_MAP.get(spark_type)

            if cast_expr:
                lines.append(f'df_typed = df_typed.withColumn("{alias}", col("{alias}").cast({cast_expr}))')

        lines.append('')
        lines.append('df_typed.printSchema()')
        lines.append('df_typed.show(5, truncate=100)')

        return '\n'.join(lines)

    def _cell_write(self, target_schema, target_table, load_mode):
        return f'''# Write to Fabric Data Warehouse / Lakehouse
target_full = f"{{target_schema}}.{{target_table}}"
df_final = df_typed if 'df_typed' in dir() else df_selected

# Try synapsesql (Warehouse) first, fall back to saveAsTable (Lakehouse/Delta)
try:
    df_final.write \\
        .mode(load_mode) \\
        .synapsesql(target_full)
    print(f"✅ Written via synapsesql (Warehouse) to {{target_full}}")
except AttributeError:
    print("ℹ️ synapsesql not available — writing as Delta table (Lakehouse)")
    df_final.write \\
        .mode(load_mode) \\
        .format("delta") \\
        .option("mergeSchema", "true") \\
        .option("overwriteSchema", "true" if load_mode == "overwrite" else "false") \\
        .saveAsTable(target_full)
    print(f"✅ Written via saveAsTable (Delta/Lakehouse) to {{target_full}}")

print(f"   Mode: {{load_mode}}")
print(f"   Rows: {{df_final.count()}}")'''

    def _cell_summary_log(self, source_path, target_schema, target_table, load_mode, selected_columns):
        col_names = [c.get('alias', c['name']) for c in selected_columns]
        col_list_str = ', '.join([f'"{c}"' for c in col_names])
        num_cols = len(selected_columns)

        return f'''# ========================================
# Summary & Verification Log
# ========================================
from datetime import datetime

print("=" * 60)
print("  JSON-to-Fabric Pipeline — Execution Summary")
print("=" * 60)
print()

# Source info
print(f"📂 Source Path:    {{source_path}}")
print(f"🎯 Target Table:   {{target_schema}}.{{target_table}}")
print(f"📝 Load Mode:      {{load_mode}}")
print(f"📊 Columns:        {num_cols}")
print()

# Column details
print("--- Column Mapping ---")
selected_cols = [{col_list_str}]
for i, col_name in enumerate(selected_cols, 1):
    print(f"  {{i:>2}}. {{col_name}}")
print()

# Data verification
target_full = f"{{target_schema}}.{{target_table}}"
try:
    df_verify = spark.sql(f"SELECT COUNT(*) as row_count FROM {{target_full}}")
    row_count = df_verify.collect()[0]["row_count"]
    print(f"✅ Target table row count: {{row_count:,}}")
except Exception as e:
    print(f"⚠️  Could not verify target table: {{e}}")

# Schema verification
try:
    df_schema = spark.sql(f"DESCRIBE TABLE {{target_full}}")
    table_cols = [row.col_name for row in df_schema.collect() if not row.col_name.startswith("#")]
    print(f"✅ Target table columns: {{len(table_cols)}}")
    missing = [c for c in selected_cols if c not in table_cols]
    extra = [c for c in table_cols if c not in selected_cols]
    if missing:
        print(f"⚠️  Missing in table: {{missing}}")
    if extra:
        print(f"ℹ️  Extra in table (not in this load): {{extra}}")
    print()
    print("--- Target Table Schema ---")
    df_schema.show(50, truncate=100)
except Exception as e:
    print(f"⚠️  Could not describe table: {{e}}")

# Sample data from target
try:
    print("--- Sample Data (first 5 rows) ---")
    spark.sql(f"SELECT * FROM {{target_full}} LIMIT 5").show(5, truncate=100)
except Exception as e:
    print(f"⚠️  Could not read sample: {{e}}")

print()
print(f"🕐 Completed at: {{datetime.now().strftime(\'%Y-%m-%d %H:%M:%S\')}}")
print("=" * 60)'''

    def _cell_merge_write(self, target_schema, target_table, merge_keys, selected_columns):
        key_conditions = ' AND '.join([f'target.{k} = source.{k}' for k in merge_keys])
        update_cols = [c.get('alias', c['name']) for c in selected_columns if c.get('alias', c['name']) not in merge_keys]
        update_set = ', '.join([f'target.{c} = source.{c}' for c in update_cols])
        insert_cols = [c.get('alias', c['name']) for c in selected_columns]
        insert_list = ', '.join(insert_cols)
        insert_vals = ', '.join([f'source.{c}' for c in insert_cols])

        return f'''# Merge (Upsert) into Fabric Data Warehouse / Lakehouse
target_full = f"{{target_schema}}.{{target_table}}"
df_final = df_typed if 'df_typed' in dir() else df_selected

# Create temp view for merge
df_final.createOrReplaceTempView("source_data")

# For Lakehouse (Delta), ensure the target table exists as Delta first
# The CREATE TABLE cell above should have handled this

merge_sql = """
MERGE INTO {{target_full}} AS target
USING source_data AS source
ON {key_conditions}
WHEN MATCHED THEN UPDATE SET
    {update_set}
WHEN NOT MATCHED THEN INSERT
    ({insert_list})
    VALUES ({insert_vals})
"""

try:
    spark.sql(merge_sql)
    print(f"✅ Merge completed into {{target_full}}")
    print(f"   Keys: {', '.join(merge_keys)}")
except Exception as e:
    print(f"⚠️ Merge failed: {{e}}")
    print("ℹ️ Falling back to append mode...")
    df_final.write \\
        .mode("append") \\
        .format("delta") \\
        .saveAsTable(target_full)
    print(f"✅ Fallback: appended {{df_final.count()}} rows to {{target_full}}")'''
