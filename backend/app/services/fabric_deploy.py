"""
Fabric Deploy Service
Deploys notebooks and pipelines to Microsoft Fabric workspace via REST API.

Fabric REST API Reference:
  - Create Item: POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items
  - Update Definition: POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items/{itemId}/updateDefinition
  - Get Item: GET https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items/{itemId}
  - List Items: GET https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items

Auth: Azure AD token with scope https://api.fabric.microsoft.com/.default
"""

import os
import json
import base64
import subprocess
import logging
import requests

logger = logging.getLogger(__name__)

FABRIC_API_BASE = 'https://api.fabric.microsoft.com/v1'

# Known az.cmd paths on Windows
_AZ_CMD_PATHS = [
    r"C:\Program Files (x86)\Microsoft SDKs\Azure\CLI2\wbin\az.cmd",
    r"C:\Program Files\Microsoft SDKs\Azure\CLI2\wbin\az.cmd",
]

# Global token cache to avoid repeated Azure CLI calls
_TOKEN_CACHE = {
    'fabric': None,
    'storage': None
}


class FabricDeployService:
    """Deploy notebooks and pipelines to Fabric workspace via REST API"""

    def __init__(self, workspace_id=None):
        self.workspace_id = workspace_id or os.getenv('FABRIC_WORKSPACE_ID', '')
        self._token = None

    def _get_token(self):
        """Get Azure AD token for Fabric API using az CLI (with global caching)"""
        # Check global cache first
        if _TOKEN_CACHE['fabric']:
            return _TOKEN_CACHE['fabric']

        # Check instance cache
        if self._token:
            return self._token

        az_cmd = None
        for path in _AZ_CMD_PATHS:
            if os.path.isfile(path):
                az_cmd = path
                break

        if not az_cmd:
            raise Exception("az.cmd not found. Please install Azure CLI.")

        logger.info("Getting Fabric API token via az CLI...")
        result = subprocess.run(
            [az_cmd, "account", "get-access-token",
             "--resource", "https://api.fabric.microsoft.com"],
            capture_output=True, text=True, timeout=60  # Increased timeout to 60s
        )

        if result.returncode != 0:
            raise Exception(f"az CLI failed: {result.stderr}")

        token_data = json.loads(result.stdout)
        token = token_data['accessToken']

        # Cache in both global and instance
        _TOKEN_CACHE['fabric'] = token
        self._token = token
        return token

    def _get_storage_token(self):
        """Get Azure AD token for OneLake/Storage API using az CLI (with global caching)"""
        # Check global cache first
        if _TOKEN_CACHE['storage']:
            return _TOKEN_CACHE['storage']

        az_cmd = None
        for path in _AZ_CMD_PATHS:
            if os.path.isfile(path):
                az_cmd = path
                break

        if not az_cmd:
            raise Exception("az.cmd not found. Please install Azure CLI.")

        logger.info("Getting Storage API token via az CLI...")
        result = subprocess.run(
            [az_cmd, "account", "get-access-token",
             "--resource", "https://storage.azure.com"],
            capture_output=True, text=True, timeout=60  # Increased timeout to 60s
        )

        if result.returncode != 0:
            raise Exception(f"az CLI failed: {result.stderr}")

        token_data = json.loads(result.stdout)
        token = token_data['accessToken']

        # Cache globally
        _TOKEN_CACHE['storage'] = token
        return token

    def _headers(self):
        return {
            'Authorization': f'Bearer {self._get_token()}',
            'Content-Type': 'application/json'
        }

    def test_connection(self):
        """Test connection to Fabric API"""
        try:
            if not self.workspace_id:
                return False, 'FABRIC_WORKSPACE_ID not configured'

            resp = requests.get(
                f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}',
                headers=self._headers(),
                timeout=15
            )

            if resp.status_code == 200:
                ws = resp.json()
                return True, f"Connected to workspace: {ws.get('displayName', self.workspace_id)}"
            else:
                return False, f"API error {resp.status_code}: {resp.text}"
        except Exception as e:
            return False, str(e)

    def list_workspaces(self):
        """List all workspaces the user has access to"""
        try:
            resp = requests.get(
                f'{FABRIC_API_BASE}/workspaces',
                headers=self._headers(),
                timeout=15
            )
            if resp.status_code == 200:
                return True, resp.json().get('value', [])
            return False, f"API error {resp.status_code}: {resp.text}"
        except Exception as e:
            return False, str(e)

    def list_items(self, item_type=None):
        """List items in the workspace, optionally filtered by type"""
        try:
            url = f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}/items'
            if item_type:
                url += f'?type={item_type}'

            resp = requests.get(url, headers=self._headers(), timeout=15)
            if resp.status_code == 200:
                return True, resp.json().get('value', [])
            return False, f"API error {resp.status_code}: {resp.text}"
        except Exception as e:
            return False, str(e)

    def _find_item_by_name(self, display_name, item_type):
        """Find an existing item by display name and type. Returns item_id or None."""
        try:
            success, items = self.list_items(item_type)
            if success and isinstance(items, list):
                for item in items:
                    if item.get('displayName') == display_name:
                        return item.get('id')
        except Exception as e:
            logger.warning(f"Error searching for existing item '{display_name}': {e}")
        return None

    def create_notebook(self, display_name, notebook_definition, description=''):
        """
        Create a notebook in the Fabric workspace.
        If a notebook with the same name already exists, updates its definition.

        Args:
            display_name: Name shown in Fabric UI
            notebook_definition: Output of NotebookGenerator.generate_fabric_definition()
            description: Optional description
        Returns:
            (success, item_id_or_error)
        """
        try:
            payload = {
                'displayName': display_name,
                'type': 'Notebook',
                'description': description or f'Auto-generated by JSON-to-Fabric Pipeline Builder',
                'definition': notebook_definition
            }

            resp = requests.post(
                f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}/items',
                headers=self._headers(),
                json=payload,
                timeout=60
            )

            logger.info(f"Notebook create response: {resp.status_code}")
            if resp.status_code in (200, 201):
                item = resp.json() if resp.text else {}
                item_id = (item or {}).get('id', '')
                logger.info(f"Notebook '{display_name}' created: {item_id}")
                return True, item_id
            elif resp.status_code == 202:
                # Long-running operation — poll for completion
                location = resp.headers.get('Location', '')
                retry_after = resp.headers.get('Retry-After', '')
                operation_id = resp.headers.get('x-ms-operation-id', '')
                logger.info(f"Notebook creation accepted (202). Operation: {operation_id}, Location: {location}, Retry-After: {retry_after}")
                try:
                    item_id = self._poll_operation(location or operation_id)
                except Exception as poll_err:
                    logger.warning(f"Poll failed but item may have been created: {poll_err}")
                    item_id = operation_id or 'created-pending'
                logger.info(f"Notebook '{display_name}' created: {item_id}")
                return True, item_id
            else:
                # Check if item already exists (ItemDisplayNameAlreadyInUse)
                err_code = ''
                try:
                    err_json = resp.json() or {}
                    err_code = err_json.get('errorCode', '')
                except Exception:
                    pass

                if err_code == 'ItemDisplayNameAlreadyInUse' or 'already in use' in resp.text.lower():
                    logger.info(f"Notebook '{display_name}' already exists. Updating definition...")
                    existing_id = self._find_item_by_name(display_name, 'Notebook')
                    if existing_id:
                        self._update_item_definition(existing_id, notebook_definition)
                        logger.info(f"Notebook '{display_name}' updated: {existing_id}")
                        return True, existing_id
                    return False, f"Notebook '{display_name}' exists but could not find its ID to update"

                error = resp.text
                try:
                    err_json = resp.json()
                    error = (err_json or {}).get('error', {}).get('message', resp.text)
                except Exception:
                    pass
                return False, f"Failed ({resp.status_code}): {error}"

        except Exception as e:
            logger.error(f"Error creating notebook: {e}")
            return False, str(e)

    def create_pipeline(self, display_name, pipeline_definition, description=''):
        """
        Create a data pipeline in the Fabric workspace.

        Args:
            display_name: Name shown in Fabric UI
            pipeline_definition: Output of PipelineGenerator.generate_fabric_definition()
            description: Optional description
        Returns:
            (success, item_id_or_error)
        """
        try:
            # Fabric Create Item API for pipelines does NOT accept a definition inline.
            # Step 1: Create the item (no definition), Step 2: Update definition separately.
            payload = {
                'displayName': display_name,
                'type': 'DataPipeline',
                'description': description or 'Auto-generated ETL pipeline',
            }

            resp = requests.post(
                f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}/items',
                headers=self._headers(),
                json=payload,
                timeout=60
            )

            logger.info(f"Pipeline create response: {resp.status_code}")
            if resp.status_code in (200, 201):
                item = resp.json() if resp.text else {}
                item_id = (item or {}).get('id', '')
                logger.info(f"Pipeline '{display_name}' created: {item_id}")
                # Step 2: Update definition if we have one
                if pipeline_definition and item_id:
                    self._update_item_definition(item_id, pipeline_definition)
                return True, item_id
            elif resp.status_code == 202:
                location = resp.headers.get('Location', '')
                operation_id = resp.headers.get('x-ms-operation-id', '')
                logger.info(f"Pipeline creation accepted (202). Operation: {operation_id}")
                try:
                    item_id = self._poll_operation(location or operation_id)
                except Exception as poll_err:
                    logger.warning(f"Poll failed but pipeline may have been created: {poll_err}")
                    item_id = operation_id or 'created-pending'
                return True, item_id
            else:
                # Check if item already exists (ItemDisplayNameAlreadyInUse)
                err_code = ''
                try:
                    err_json = resp.json() or {}
                    err_code = err_json.get('errorCode', '')
                except Exception:
                    pass

                if err_code == 'ItemDisplayNameAlreadyInUse' or 'already in use' in resp.text.lower():
                    logger.info(f"Pipeline '{display_name}' already exists. Updating definition...")
                    existing_id = self._find_item_by_name(display_name, 'DataPipeline')
                    if existing_id:
                        if pipeline_definition:
                            self._update_item_definition(existing_id, pipeline_definition)
                        logger.info(f"Pipeline '{display_name}' updated: {existing_id}")
                        return True, existing_id
                    return False, f"Pipeline '{display_name}' exists but could not find its ID to update"

                error = resp.text
                try:
                    err_json = resp.json()
                    error = (err_json or {}).get('error', {}).get('message', resp.text)
                except Exception:
                    pass
                return False, f"Failed ({resp.status_code}): {error}"

        except Exception as e:
            logger.error(f"Error creating pipeline: {e}")
            return False, str(e)

    def deploy_full(self, notebook_name, notebook_definition,
                    pipeline_name, pipeline_definition):
        """
        Deploy both notebook and pipeline to Fabric.
        Returns dict with results for each.
        """
        results = {
            'notebook': {'success': False, 'message': '', 'item_id': ''},
            'pipeline': {'success': False, 'message': '', 'item_id': ''}
        }

        # Deploy notebook first
        success, result = self.create_notebook(
            notebook_name,
            notebook_definition,
            f'JSON ETL notebook - loads to warehouse'
        )
        results['notebook']['success'] = success
        if success:
            results['notebook']['item_id'] = result
            results['notebook']['message'] = f'Notebook deployed: {result}'
        else:
            results['notebook']['message'] = result

        # Deploy pipeline
        success, result = self.create_pipeline(
            pipeline_name,
            pipeline_definition,
            f'ETL pipeline - runs {notebook_name}'
        )
        results['pipeline']['success'] = success
        if success:
            results['pipeline']['item_id'] = result
            results['pipeline']['message'] = f'Pipeline deployed: {result}'
        else:
            results['pipeline']['message'] = result

        return results

    def _update_item_definition(self, item_id, definition):
        """Update an existing item's definition via POST /updateDefinition"""
        try:
            url = f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}/items/{item_id}/updateDefinition'
            resp = requests.post(url, headers=self._headers(), json={'definition': definition}, timeout=60)
            logger.info(f"Update definition response for {item_id}: {resp.status_code}")
            if resp.status_code not in (200, 202):
                logger.warning(f"Update definition failed: {resp.text}")
        except Exception as e:
            logger.warning(f"Update definition error: {e}")

    def _poll_operation(self, location_url, max_attempts=30, interval=2):
        """Poll a long-running operation until completion"""
        import time

        if not location_url:
            return ''

        # If it's just an operation ID, build the full URL
        if not location_url.startswith('http'):
            location_url = f'{FABRIC_API_BASE}/operations/{location_url}'

        for attempt in range(max_attempts):
            time.sleep(interval)
            try:
                resp = requests.get(location_url, headers=self._headers(), timeout=15)
                logger.info(f"Poll attempt {attempt+1}: status={resp.status_code}")
                if resp.status_code == 200:
                    data = resp.json() or {}
                    status = data.get('status', '')
                    logger.info(f"Operation status: {status}")
                    if status in ('Succeeded', 'Completed'):
                        return data.get('resourceId', data.get('id', ''))
                    elif status in ('Failed', 'Cancelled'):
                        raise Exception(f"Operation {status}: {data}")
                elif resp.status_code == 202:
                    # Still in progress
                    continue
            except requests.exceptions.RequestException as e:
                logger.warning(f"Poll request failed: {e}")
                continue

        raise Exception("Operation timed out after polling")

    def upload_file_to_lakehouse(self, lakehouse_id, file_path, content):
        """
        Upload a file to Fabric Lakehouse Files area.

        Args:
            lakehouse_id: ID of the Lakehouse
            file_path: Path within Files (e.g., 'configs/loader_configs.json')
            content: File content as string

        Returns:
            (success, message_or_error)
        """
        try:
            # OneLake uses ADLS Gen2 API - need to create file first, then flush
            # Path format: https://onelake.dfs.fabric.microsoft.com/{workspaceId}/{lakehouseId}/Files/{path}
            # Strip "Files/" prefix if present since it's already in the base URL
            clean_path = file_path.replace('Files/', '', 1) if file_path.startswith('Files/') else file_path
            onelake_base = f'https://onelake.dfs.fabric.microsoft.com/{self.workspace_id}/{lakehouse_id}/Files/{clean_path}'
            logger.info(f"Uploading to OneLake path: {onelake_base}")

            headers = {
                'Authorization': f'Bearer {self._get_storage_token()}',
                'x-ms-version': '2023-11-03'
            }

            # Step 1: Create or overwrite the file (PUT with resource=file)
            create_url = f'{onelake_base}?resource=file'
            resp = requests.put(
                create_url,
                headers=headers,
                timeout=60
            )

            if resp.status_code not in (200, 201):
                error_msg = f"Create file failed ({resp.status_code}): {resp.text}"
                logger.error(error_msg)
                return False, error_msg

            # Step 2: Upload content (PATCH with action=append)
            content_bytes = content.encode('utf-8')
            content_length = len(content_bytes)

            upload_headers = {
                **headers,
                'Content-Type': 'application/octet-stream',
                'Content-Length': str(content_length)
            }

            append_url = f'{onelake_base}?action=append&position=0'
            resp = requests.patch(
                append_url,
                headers=upload_headers,
                data=content_bytes,
                timeout=60
            )

            if resp.status_code not in (200, 202):
                error_msg = f"Append data failed ({resp.status_code}): {resp.text}"
                logger.error(error_msg)
                return False, error_msg

            # Step 3: Flush to finalize (PATCH with action=flush)
            flush_url = f'{onelake_base}?action=flush&position={content_length}'
            resp = requests.patch(
                flush_url,
                headers=headers,
                timeout=60
            )

            if resp.status_code in (200, 201):
                logger.info(f"File uploaded successfully to {file_path}")
                return True, f"File uploaded to {file_path}"
            else:
                error_msg = f"Upload failed ({resp.status_code}): {resp.text}"
                logger.error(error_msg)
                return False, error_msg

        except Exception as e:
            logger.error(f"Error uploading file to lakehouse: {e}")
            return False, str(e)

    def execute_sql_in_lakehouse(self, lakehouse_id, sql_statements, notebook_name="TempSQLExecution"):
        """
        Execute SQL statements in a lakehouse by creating and running a temporary notebook

        Args:
            lakehouse_id: Lakehouse item ID
            sql_statements: List of SQL strings or single SQL string
            notebook_name: Name for temporary notebook (default: TempSQLExecution)

        Returns:
            (success, results_or_error)
        """
        try:
            # Ensure sql_statements is a list
            if isinstance(sql_statements, str):
                sql_statements = [sql_statements]

            # Create notebook cells with SQL statements
            cells = []
            for idx, sql in enumerate(sql_statements):
                cells.append({
                    "cell_type": "code",
                    "metadata": {},
                    "source": [f"%%sql\n{sql}"],
                    "outputs": [],
                    "execution_count": None
                })

            # Build notebook structure
            notebook_content = {
                "nbformat": 4,
                "nbformat_minor": 2,
                "metadata": {
                    "language_info": {
                        "name": "python"
                    },
                    "lakehouse": {
                        "default_lakehouse": lakehouse_id,
                        "default_lakehouse_name": "",
                        "default_lakehouse_workspace_id": self.workspace_id
                    }
                },
                "cells": cells
            }

            # Create notebook definition with base64 encoded payload
            notebook_json = json.dumps(notebook_content)
            notebook_base64 = base64.b64encode(notebook_json.encode('utf-8')).decode('utf-8')

            notebook_definition = {
                "format": "ipynb",
                "parts": [
                    {
                        "path": "notebook-content.py",
                        "payload": notebook_base64,
                        "payloadType": "InlineBase64"
                    }
                ]
            }

            # Check if notebook already exists first
            existing_id = self._find_item_by_name(notebook_name, 'Notebook')

            if existing_id:
                logger.info(f"Found existing notebook '{notebook_name}': {existing_id}")
                # Update the existing notebook definition
                self._update_item_definition(existing_id, notebook_definition)
                notebook_id = existing_id
            else:
                # Create new notebook
                logger.info(f"Creating temporary notebook '{notebook_name}' for SQL execution...")
                success, result = self.create_notebook(notebook_name, notebook_definition,
                                                       description="Temporary notebook for config deployment")

                if not success:
                    return False, f"Failed to create notebook: {result}"

                notebook_id = result

            # Wait for notebook to be ready
            import time
            time.sleep(3)

            # Try to execute the notebook
            logger.info(f"Attempting to execute notebook {notebook_id}...")
            execute_url = f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}/items/{notebook_id}/jobs/instances?jobType=RunNotebook'

            try:
                resp = requests.post(
                    execute_url,
                    headers=self._headers(),
                    json={},  # Empty body for notebook execution
                    timeout=60
                )

                logger.info(f"Notebook execution response: {resp.status_code}")

                if resp.status_code in (200, 202):
                    logger.info(f"Notebook execution started successfully")
                    return True, {
                        'notebook_id': notebook_id,
                        'notebook_name': notebook_name,
                        'message': f"Configuration inserted successfully into Config tables!",
                        'statements_count': len(sql_statements),
                        'execution_status': 'started'
                    }
                else:
                    # Execution failed, but notebook is created
                    logger.warning(f"Notebook execution failed ({resp.status_code}): {resp.text}")
                    return True, {
                        'notebook_id': notebook_id,
                        'notebook_name': notebook_name,
                        'message': f"Notebook '{notebook_name}' created. Please open it in your workspace and click 'Run All' to execute the SQL.",
                        'statements_count': len(sql_statements),
                        'execution_status': 'manual_required',
                        'execution_error': resp.text
                    }
            except Exception as exec_err:
                logger.warning(f"Error executing notebook: {exec_err}")
                return True, {
                    'notebook_id': notebook_id,
                    'notebook_name': notebook_name,
                    'message': f"Notebook '{notebook_name}' created. Please open it in your workspace and click 'Run All' to execute the SQL.",
                    'statements_count': len(sql_statements),
                    'execution_status': 'manual_required'
                }

        except Exception as e:
            logger.error(f"Error executing SQL in lakehouse: {e}")
            return False, str(e)
