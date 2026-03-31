"""
JSON Parser Service
Recursively walks JSON structure, detects types, handles nested objects/arrays
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Map Python types to Spark SQL types
TYPE_MAP = {
    'string': 'StringType',
    'integer': 'IntegerType',
    'long': 'LongType',
    'float': 'DoubleType',
    'boolean': 'BooleanType',
    'null': 'StringType',
    'date': 'DateType',
    'timestamp': 'TimestampType',
    'object': 'StructType',
    'array': 'ArrayType',
}

FABRIC_TYPE_MAP = {
    'string': 'VARCHAR(4000)',
    'integer': 'INT',
    'long': 'BIGINT',
    'float': 'DECIMAL(18,6)',
    'boolean': 'BIT',
    'null': 'VARCHAR(4000)',
    'date': 'DATE',
    'timestamp': 'DATETIME2',
}


def _detect_type(value: Any) -> str:
    """Detect the JSON field type"""
    if value is None:
        return 'null'
    if isinstance(value, bool):
        return 'boolean'
    if isinstance(value, int):
        if abs(value) > 2147483647:
            return 'long'
        return 'integer'
    if isinstance(value, float):
        return 'float'
    if isinstance(value, dict):
        return 'object'
    if isinstance(value, list):
        return 'array'
    if isinstance(value, str):
        # Try to detect dates
        if _is_date(value):
            return 'date'
        if _is_timestamp(value):
            return 'timestamp'
        return 'string'
    return 'string'


def _is_date(s: str) -> bool:
    """Check if string looks like a date (YYYY-MM-DD)"""
    import re
    return bool(re.match(r'^\d{4}-\d{2}-\d{2}$', s))


def _is_timestamp(s: str) -> bool:
    """Check if string looks like a timestamp"""
    import re
    return bool(re.match(r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}', s))


class JsonParserService:
    """Service to parse JSON and extract schema tree"""

    def parse_schema(self, data: Any, path: str = '', depth: int = 0) -> list:
        """
        Recursively parse JSON and return a schema tree.
        Each node: { id, name, path, type, spark_type, fabric_type, children, is_array, sample_value, depth }
        """
        nodes = []

        if isinstance(data, list):
            # For arrays, analyze the first element (or merge multiple)
            if len(data) == 0:
                return nodes
            # Merge schema from multiple array elements for better coverage
            merged = self._merge_objects(data[:20]) if isinstance(data[0], dict) else data[0]
            return self.parse_schema(merged, path, depth)

        if isinstance(data, dict):
            for key, value in data.items():
                current_path = f"{path}.{key}" if path else key
                node_id = current_path.replace('.', '_').replace('[', '_').replace(']', '')
                detected_type = _detect_type(value)

                node = {
                    'id': node_id,
                    'name': key,
                    'path': current_path,
                    'type': detected_type,
                    'spark_type': TYPE_MAP.get(detected_type, 'StringType'),
                    'fabric_type': FABRIC_TYPE_MAP.get(detected_type, 'VARCHAR(4000)'),
                    'children': [],
                    'is_array': detected_type == 'array',
                    'is_object': detected_type == 'object',
                    'sample_value': self._get_sample(value),
                    'depth': depth,
                }

                if detected_type == 'object' and isinstance(value, dict):
                    node['children'] = self.parse_schema(value, current_path, depth + 1)
                elif detected_type == 'array' and isinstance(value, list) and len(value) > 0:
                    first_elem = value[0]
                    if isinstance(first_elem, dict):
                        merged = self._merge_objects(value[:20])
                        # For array of objects, use [*] notation in path for children
                        array_path = f"{current_path}[*]"
                        node['children'] = self.parse_schema(merged, array_path, depth + 1)
                        node['array_element_type'] = 'object'
                    else:
                        node['array_element_type'] = _detect_type(first_elem)

                nodes.append(node)

        return nodes

    def _merge_objects(self, objects: list) -> dict:
        """Merge multiple dict objects to get complete schema coverage"""
        merged = {}
        for obj in objects:
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key not in merged or merged[key] is None:
                        merged[key] = value
        return merged

    def _get_sample(self, value: Any) -> str:
        """Get a safe sample value for display"""
        if value is None:
            return 'null'
        if isinstance(value, (dict, list)):
            import json
            s = json.dumps(value, default=str)
            return s[:100] + '...' if len(s) > 100 else s
        return str(value)[:100]

    def extract_sample(self, data: Any, max_rows: int = 5) -> list:
        """Extract sample rows for preview table"""
        if isinstance(data, list):
            rows = data[:max_rows]
        elif isinstance(data, dict):
            # Single object - wrap in list
            rows = [data]
        else:
            return []

        # Flatten nested fields for display
        flat_rows = []
        for row in rows:
            if isinstance(row, dict):
                flat = self._flatten_dict(row)
                flat_rows.append(flat)

        return flat_rows

    def _flatten_dict(self, d: dict, parent_key: str = '', sep: str = '.') -> dict:
        """Flatten nested dict: {"a": {"b": 1}} -> {"a.b": 1}"""
        items = {}
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.update(self._flatten_dict(v, new_key, sep))
            elif isinstance(v, list):
                if len(v) > 0 and isinstance(v[0], dict):
                    items[new_key] = f"[{len(v)} objects]"
                else:
                    items[new_key] = str(v)[:100]
            else:
                items[new_key] = v
        return items

    def get_stats(self, data: Any) -> dict:
        """Get statistics about the JSON data"""
        stats = {
            'is_array': isinstance(data, list),
            'record_count': len(data) if isinstance(data, list) else 1,
            'top_level_fields': 0,
            'total_fields': 0,
            'max_depth': 0,
            'has_nested_objects': False,
            'has_arrays': False,
        }

        if isinstance(data, list) and len(data) > 0:
            sample = data[0] if isinstance(data[0], dict) else data
        elif isinstance(data, dict):
            sample = data
        else:
            return stats

        if isinstance(sample, dict):
            stats['top_level_fields'] = len(sample)
            self._count_fields(sample, stats, depth=0)

        return stats

    def _count_fields(self, obj: dict, stats: dict, depth: int):
        """Recursively count fields and track depth"""
        if not isinstance(obj, dict):
            return
        stats['max_depth'] = max(stats['max_depth'], depth)
        for key, value in obj.items():
            stats['total_fields'] += 1
            if isinstance(value, dict):
                stats['has_nested_objects'] = True
                self._count_fields(value, stats, depth + 1)
            elif isinstance(value, list):
                stats['has_arrays'] = True
                if len(value) > 0 and isinstance(value[0], dict):
                    self._count_fields(value[0], stats, depth + 1)
