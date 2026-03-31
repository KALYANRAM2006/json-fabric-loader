# Updated apply_column_mapping function to support UNLIMITED array explosion levels
# Replace the existing apply_column_mapping function with this one

def apply_column_mapping(df, column_mapping):
    """Apply column mapping with UNLIMITED nested array explosion support"""
    if not column_mapping:
        return df

    array_paths = [m for m in column_mapping if '[*]' in m['json_path']]

    if not array_paths:
        # No arrays to explode - simple column selection
        select_exprs = []

        for col_map in column_mapping:
            json_path = col_map['json_path'].lstrip('$.')
            column_name = col_map['column_name']
            data_type = col_map.get('data_type', 'STRING')

            sanitized_name = sanitize_column_name(column_name)
            expr = safe_select_field(df, '', json_path, data_type)
            select_exprs.append(expr.alias(sanitized_name))

        result_df = df.select(*select_exprs)
    else:
        # Determine maximum explosion depth
        import builtins
        max_explosions = builtins.max(path['json_path'].count('[*]') for path in array_paths)

        print(f"🔄 Detected {max_explosions} level(s) of nested arrays")

        # Find a reference path with maximum explosions to guide the explosion sequence
        reference_path = None
        for path in array_paths:
            if path['json_path'].count('[*]') == max_explosions:
                reference_path = path['json_path'].lstrip('$.')
                break

        # Parse the explosion sequence from the reference path
        path_parts = reference_path.split('[*]')

        # Progressively explode arrays level by level
        explosion_cols = []  # Track explosion column names

        for level in range(max_explosions):
            if level == 0:
                # First explosion - directly from original dataframe
                array_path = path_parts[0]
                print(f"🔄 Level {level + 1}: Exploding {array_path}")

                explosion_col = f"_exploded_{level + 1}_"
                df = df.withColumn(explosion_col, explode(col(array_path)))
                explosion_cols.append(explosion_col)
            else:
                # Subsequent explosions - from previous explosion column
                # Get the path segment between previous [*] and current [*]
                path_segment = path_parts[level].lstrip('.')

                print(f"🔄 Level {level + 1}: Exploding {path_segment}")

                # Build expression from previous explosion column
                if '.' in path_segment:
                    parts = path_segment.split('.')
                    expr = col(explosion_cols[level - 1])
                    for part in parts:
                        if part:
                            expr = expr.getField(part)
                else:
                    if path_segment:
                        expr = col(f"{explosion_cols[level - 1]}.{path_segment}")
                    else:
                        expr = col(explosion_cols[level - 1])

                explosion_col = f"_exploded_{level + 1}_"
                df = df.withColumn(explosion_col, explode(expr))
                explosion_cols.append(explosion_col)

        # Now select all mapped columns
        select_exprs = []

        for col_map in column_mapping:
            json_path = col_map['json_path'].lstrip('$.')
            column_name = col_map['column_name']
            data_type = col_map.get('data_type', 'STRING')

            sanitized_name = sanitize_column_name(column_name)

            # Count explosions in this path
            explosion_count = json_path.count('[*]')

            if explosion_count == 0:
                # No explosion needed - select from original dataframe
                expr = safe_select_field(df, '', json_path, data_type)
            else:
                # Use the appropriate explosion level
                # Get the remaining path after the last [*]
                parts = json_path.split('[*]')
                remaining_path = parts[explosion_count].lstrip('.')

                # Reference the corresponding explosion column
                base_col = explosion_cols[explosion_count - 1]
                expr = safe_select_field(df, base_col, remaining_path, data_type)

            select_exprs.append(expr.alias(sanitized_name))

        result_df = df.select(*select_exprs)

    result_df = convert_arrays_to_json(result_df)
    return result_df
