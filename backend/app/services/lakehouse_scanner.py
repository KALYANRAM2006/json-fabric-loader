"""
Lakehouse Directory Scanner Service
Scans multiple JSON files from Fabric Lakehouse to build comprehensive schema
"""

import json
import logging
import requests
from typing import Dict, List, Any, Tuple
from .fabric_deploy import FabricDeployService
from .json_parser import JsonParserService

logger = logging.getLogger(__name__)


class LakehouseScanner:
    """Service to scan Fabric Lakehouse directories and merge JSON schemas"""

    def __init__(self, workspace_id: str):
        self.workspace_id = workspace_id
        self.fabric_service = FabricDeployService(workspace_id=workspace_id)
        self.parser = JsonParserService()

    def scan_directory(
        self,
        lakehouse_id: str,
        path: str,
        max_files: int = 20,
        sample_size: int = 5,
        recursive: bool = False
    ) -> Tuple[bool, Any]:
        """
        Scan a directory in Fabric Lakehouse and merge schemas from multiple files.

        Args:
            lakehouse_id: Lakehouse item ID
            path: Path within lakehouse (e.g., 'Files/Genesys/conversations/20260311')
                  Can be single path or comma-separated paths for multi-folder scanning
            max_files: Maximum files to list
            sample_size: Number of files to sample for schema analysis
            recursive: If True, scan subdirectories recursively

        Returns:
            (success, result) where result is schema data or error message
        """
        try:
            # Handle multiple paths (comma-separated)
            paths = [p.strip() for p in path.split(',')]
            all_files = []

            for single_path in paths:
                logger.info(f"Listing files in {single_path}")
                if recursive:
                    files = self._list_files_recursive(lakehouse_id, single_path, max_files)
                else:
                    files = self._list_files(lakehouse_id, single_path, max_files)
                all_files.extend(files)

            # Remove duplicates based on path
            seen = set()
            files = []
            for f in all_files:
                if f['path'] not in seen:
                    files.append(f)
                    seen.add(f['path'])

            if not files:
                return False, f"No files found in {path}"

            logger.info(f"Found {len(files)} files, sampling {min(sample_size, len(files))}")

            # Sample files for analysis - prefer smaller files for faster processing
            # Skip very large files (> 10MB) to avoid timeouts
            MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

            def get_file_size(file_info):
                """Get file size as integer"""
                size = file_info.get('size', 0)
                try:
                    return int(size) if size else 0
                except (ValueError, TypeError):
                    return 0

            small_files = [f for f in files if get_file_size(f) < MAX_FILE_SIZE]
            large_files = [f for f in files if get_file_size(f) >= MAX_FILE_SIZE]

            logger.info(f"Files breakdown: {len(small_files)} small (< 10MB), {len(large_files)} large (>= 10MB)")

            # Prefer small files, but include a few large ones if needed
            if len(small_files) >= sample_size:
                sampled_files = small_files[:sample_size]
            else:
                # Use all small files + some large files to reach sample_size
                sampled_files = small_files + large_files[:sample_size - len(small_files)]

            logger.info(f"Sampled files: {[f.get('name', '') for f in sampled_files]}")

            # Download and parse each file
            schemas = []
            samples = []

            for file_info in sampled_files:
                file_path = file_info.get('path', '')
                logger.info(f"Reading file: {file_path}")

                success, content = self._read_file(lakehouse_id, file_path)
                if success:
                    try:
                        json_data = json.loads(content)
                        schema = self.parser.parse_schema(json_data)
                        schemas.append(schema)
                        samples.append(json_data)
                        logger.info(f"Parsed schema from {file_path}")
                    except Exception as e:
                        logger.warning(f"Failed to parse {file_path}: {e}")
                        continue

            if not schemas:
                return False, "Could not parse any files"

            # Merge all schemas
            logger.info(f"Merging {len(schemas)} schemas")
            merged_schema = self._merge_schemas(schemas)

            # Extract comprehensive sample
            merged_sample = self._merge_samples(samples)

            # Get stats
            stats = {
                'total_files_found': len(files),
                'files_sampled': len(sampled_files),
                'schemas_merged': len(schemas),
                'unique_fields': self._count_fields(merged_schema)
            }

            result = {
                'schema': merged_schema,
                'sample': merged_sample,
                'stats': stats,
                'files_scanned': [f.get('name', '') for f in sampled_files]
            }

            return True, result

        except Exception as e:
            logger.error(f"Error scanning directory: {e}")
            return False, str(e)

    def _list_files(self, lakehouse_id: str, path: str, max_files: int) -> List[Dict]:
        """List files in lakehouse directory using OneLake API"""
        try:
            # Clean path - remove Files/ prefix if present
            clean_path = path.replace('Files/', '', 1) if path.startswith('Files/') else path

            # Handle wildcards - remove *.json or other patterns from path
            # Example: "Genesys/conversations/20260311/*.json" -> "Genesys/conversations/20260311"
            if '/*' in clean_path or '\\*' in clean_path:
                # Split on wildcard and take the directory part
                clean_path = clean_path.split('/*')[0].split('\\*')[0]
                logger.info(f"Removed wildcard from path: {path} -> {clean_path}")

            # OneLake ADLS Gen2 List Path API
            # URL format: https://onelake.dfs.fabric.microsoft.com/{workspace}/{lakehouse}/Files/{path}?resource=filesystem&directory={path}&recursive=false
            base_url = f'https://onelake.dfs.fabric.microsoft.com/{self.workspace_id}/{lakehouse_id}/Files'

            headers = {
                'Authorization': f'Bearer {self.fabric_service._get_storage_token()}',
                'x-ms-version': '2023-11-03'
            }

            # List directory contents - use recursive=true to get files from subdirectories
            # ADLS Gen2 List Path API format
            list_url = f'{base_url}?resource=filesystem&directory={clean_path}&recursive=true&maxResults={max_files}'

            logger.info(f"Listing files from: {list_url}")
            resp = requests.get(list_url, headers=headers, timeout=30)

            logger.info(f"List files response: {resp.status_code}")
            logger.info(f"Response headers: {dict(resp.headers)}")
            logger.info(f"Response body (first 1000 chars): {resp.text[:1000]}")

            if resp.status_code != 200:
                logger.error(f"Failed to list files: {resp.status_code} - {resp.text[:500]}")
                return []

            # OneLake returns JSON with paths array
            json_files = []

            try:
                # Try parsing as JSON first
                data = resp.json()
                paths = data.get('paths', [])

                logger.info(f"OneLake returned {len(paths)} paths")

                for p in paths:
                    name = p.get('name', '')
                    is_dir = p.get('isDirectory', 'false')
                    # Handle both string "true"/"false" and boolean True/False
                    if isinstance(is_dir, str):
                        is_dir = is_dir.lower() == 'true'

                    logger.info(f"Path: {name}, isDirectory: {is_dir}")

                    if name.lower().endswith('.json') and not is_dir:
                        # Fix duplicate path issue - OneLake recursive returns nested paths
                        # Example: Genesys/conversations/20260311/Genesys/conversations/20260311/file.json
                        # Should be: Genesys/conversations/20260311/file.json
                        file_path = name

                        # Check for various duplicate patterns
                        if f"{clean_path}/{clean_path}/" in file_path:
                            # Duplicate entire path
                            file_path = file_path.replace(f"{clean_path}/{clean_path}/", f"{clean_path}/", 1)
                            logger.info(f"Fixed duplicate path: {name} -> {file_path}")
                        elif file_path.startswith(f"{clean_path}/") and file_path.count(clean_path) > 1:
                            # Path appears multiple times - keep only one occurrence plus filename
                            filename = file_path.split('/')[-1]
                            file_path = f"{clean_path}/{filename}"
                            logger.info(f"Fixed nested duplicate: {name} -> {file_path}")

                        json_files.append({
                            'name': name.split('/')[-1],  # Just filename
                            'path': file_path,  # Corrected path
                            'size': p.get('contentLength', 0)
                        })

                logger.info(f"Found {len(json_files)} JSON files via JSON parsing")

            except:
                # Fall back to line-by-line parsing (newline-delimited JSON)
                logger.info("Trying line-by-line JSON parsing")
                for line in resp.text.strip().split('\n'):
                    if not line.strip():
                        continue
                    try:
                        item = json.loads(line)
                        name = item.get('name', '')
                        if name.lower().endswith('.json') and not item.get('isDirectory', False):
                            json_files.append({
                                'name': name.split('/')[-1],
                                'path': f"{clean_path}/{name.split('/')[-1]}",
                                'size': item.get('contentLength', 0)
                            })
                    except:
                        continue

                logger.info(f"Found {len(json_files)} JSON files via line parsing")

            return json_files[:max_files]

        except Exception as e:
            logger.error(f"Error listing files: {e}")
            import traceback
            traceback.print_exc()
            return []

    def _parse_list_response(self, text: str) -> List[Dict]:
        """Parse OneLake list response (simplified)"""
        # This is a fallback - OneLake might return different formats
        # For now, return empty list and rely on direct file reading
        return []

    def _read_file(self, lakehouse_id: str, file_path: str) -> Tuple[bool, str]:
        """Read file content from lakehouse"""
        try:
            # OneLake file URL - path from API already includes full path from Files/
            onelake_url = f'https://onelake.dfs.fabric.microsoft.com/{self.workspace_id}/{lakehouse_id}/Files/{file_path}'

            logger.info(f"Reading from URL: {onelake_url}")

            headers = {
                'Authorization': f'Bearer {self.fabric_service._get_storage_token()}',
                'x-ms-version': '2023-11-03'
            }

            resp = requests.get(onelake_url, headers=headers, timeout=30)

            logger.info(f"Read response status: {resp.status_code}")

            if resp.status_code == 200:
                return True, resp.text
            else:
                logger.error(f"Failed to read file {file_path}: {resp.status_code}")
                return False, f"HTTP {resp.status_code}"

        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return False, str(e)

    def _merge_schemas(self, schemas: List[List[Dict]]) -> List[Dict]:
        """
        Merge multiple schema trees into a comprehensive schema.
        Combines fields from all schemas, marking presence across files.
        """
        if not schemas:
            return []

        # Start with first schema
        merged = self._deep_copy_schema(schemas[0])

        # Merge remaining schemas
        for schema in schemas[1:]:
            merged = self._merge_two_schemas(merged, schema)

        return merged

    def _deep_copy_schema(self, schema: List[Dict]) -> List[Dict]:
        """Deep copy schema structure"""
        import copy
        return copy.deepcopy(schema)

    def _merge_two_schemas(self, schema1: List[Dict], schema2: List[Dict]) -> List[Dict]:
        """Merge two schema trees"""
        merged = list(schema1)

        # Create lookup of existing nodes
        existing = {node['path']: node for node in merged}

        # Add nodes from schema2 that don't exist in schema1
        for node2 in schema2:
            path = node2['path']
            if path not in existing:
                merged.append(node2)
            else:
                # Node exists - merge children if present
                node1 = existing[path]
                if node2.get('children') and node1.get('children'):
                    node1['children'] = self._merge_two_schemas(
                        node1['children'],
                        node2['children']
                    )

        return merged

    def _merge_samples(self, samples: List[Any]) -> Any:
        """Merge sample data from multiple files"""
        if not samples:
            return None

        # If samples are objects, merge keys
        if all(isinstance(s, dict) for s in samples):
            merged = {}
            for sample in samples:
                for key, value in sample.items():
                    if key not in merged or merged[key] is None:
                        merged[key] = value
            return merged

        # If samples are arrays, return first non-empty
        if all(isinstance(s, list) for s in samples):
            for sample in samples:
                if sample:
                    return sample
            return []

        # Return first sample
        return samples[0]

    def _count_fields(self, schema: List[Dict]) -> int:
        """Count total fields in schema tree"""
        count = len(schema)
        for node in schema:
            if node.get('children'):
                count += self._count_fields(node['children'])
        return count

    def list_folders(self, lakehouse_id: str, path: str = 'Files') -> Tuple[bool, List[Dict]]:
        """
        List folders (directories) in a lakehouse path.

        Args:
            lakehouse_id: Lakehouse item ID
            path: Path within lakehouse (default: 'Files')

        Returns:
            (success, folders_list) where folders_list contains folder info
        """
        try:
            clean_path = path.replace('Files/', '', 1) if path.startswith('Files/') else path

            onelake_url = f'https://onelake.dfs.fabric.microsoft.com/{self.workspace_id}/{lakehouse_id}/Files/{clean_path}'

            headers = {
                'Authorization': f'Bearer {self.fabric_service._get_storage_token()}',
                'x-ms-version': '2023-11-03'
            }

            list_url = f'{onelake_url}?resource=filesystem&recursive=false&directory={clean_path}'

            resp = requests.get(list_url, headers=headers, timeout=30)

            if resp.status_code != 200:
                logger.error(f"Failed to list folders: {resp.status_code}")
                return False, []

            try:
                data = resp.json()
                paths = data.get('paths', [])
            except:
                paths = []

            # Filter for directories only
            folders = [
                {
                    'name': p.get('name', ''),
                    'path': f"{clean_path}/{p.get('name', '')}",
                    'isDirectory': p.get('isDirectory', False)
                }
                for p in paths
                if p.get('isDirectory', False)
            ]

            return True, folders

        except Exception as e:
            logger.error(f"Error listing folders: {e}")
            return False, []

    def _list_files_recursive(self, lakehouse_id: str, path: str, max_files: int) -> List[Dict]:
        """List all JSON files recursively in directory and subdirectories"""
        all_files = []

        def scan_folder(folder_path):
            if len(all_files) >= max_files:
                return

            # Get files in current folder
            files = self._list_files(lakehouse_id, folder_path, max_files - len(all_files))
            all_files.extend(files)

            # Get subdirectories
            success, folders = self.list_folders(lakehouse_id, folder_path)
            if success:
                for folder in folders:
                    if len(all_files) >= max_files:
                        break
                    scan_folder(folder['path'])

        scan_folder(path)
        return all_files[:max_files]
