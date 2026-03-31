"""
API Routes for JSON-to-Fabric Pipeline Builder
"""

from flask import Blueprint, request, jsonify, send_file, Response, stream_with_context
from .services.json_parser import JsonParserService
from .services.notebook_generator import NotebookGenerator
from .services.pipeline_generator import PipelineGenerator
from .services.fabric_deploy import FabricDeployService
from .services.claude_chat import ClaudeChatService
from .services.notebook_healer import NotebookHealer
from .services.notebook_reviewer import NotebookReviewer
from .services.universal_loader_config import UniversalLoaderConfigService
from .services.lakehouse_scanner import LakehouseScanner
from .services.ai_lakehouse_analyzer import AILakehouseAnalyzer
from .services.warehouse_config_service import WarehouseConfigService
import logging
import json
import tempfile
import os

logger = logging.getLogger(__name__)
api_bp = Blueprint('api', __name__)


def _lookup_lakehouse_id(workspace_id, lakehouse_name):
    """Look up a Lakehouse item ID by name in the given workspace."""
    if not workspace_id or not lakehouse_name:
        return ''
    try:
        deployer = FabricDeployService(workspace_id=workspace_id)
        success, items = deployer.list_items(item_type='Lakehouse')
        logger.info(f"Looking for lakehouse: '{lakehouse_name}' (len={len(lakehouse_name)}, repr={repr(lakehouse_name)}) in workspace: {workspace_id}")
        logger.info(f"List items success: {success}, items count: {len(items) if isinstance(items, list) else 'N/A'}")
        if not success:
            logger.error(f"List items failed with error: {items}")
        if success and isinstance(items, list):
            lakehouse_names = [item.get('displayName') for item in items]
            logger.info(f"Available lakehouses: {lakehouse_names}")
            for item in items:
                item_name = item.get('displayName', '')
                # Strip whitespace and compare case-insensitively for better matching
                item_name_clean = item_name.strip()
                lakehouse_name_clean = lakehouse_name.strip()

                logger.info(f"Comparing: '{item_name}' (len={len(item_name)}, repr={repr(item_name)}) == '{lakehouse_name}' (len={len(lakehouse_name)})")
                logger.info(f"  Clean comparison: '{item_name_clean}' == '{lakehouse_name_clean}': {item_name_clean == lakehouse_name_clean}")
                logger.info(f"  Case-insensitive: {item_name_clean.lower() == lakehouse_name_clean.lower()}")

                # Try exact match first, then case-insensitive
                if item_name == lakehouse_name or item_name_clean.lower() == lakehouse_name_clean.lower():
                    logger.info(f"✓ MATCH FOUND! Lakehouse ID: {item.get('id')}")
                    return item.get('id', '')

            # If no match found, show detailed comparison
            logger.error(f"❌ NO MATCH FOUND!")
            logger.error(f"   Searched for: '{lakehouse_name}' (bytes: {lakehouse_name.encode('utf-8')})")
            logger.error(f"   Available options:")
            for item in items:
                logger.error(f"     - '{item.get('displayName')}' (bytes: {item.get('displayName', '').encode('utf-8')})")
        logger.warning(f"Lakehouse '{lakehouse_name}' not found in workspace")
    except Exception as e:
        logger.warning(f"Could not look up lakehouse '{lakehouse_name}': {e}")
        import traceback
        logger.error(traceback.format_exc())
    return ''


@api_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'service': 'json-fabric-loader'})


@api_bp.route('/parse-json', methods=['POST'])
def parse_json():
    """Parse JSON and return schema tree with detected types"""
    try:
        data = request.get_json()

        json_input = data.get('json_data')
        source_type = data.get('source_type', 'raw')  # raw, file, url

        if not json_input:
            return jsonify({'error': 'No JSON data provided'}), 400

        # Parse the JSON string if it's raw
        if isinstance(json_input, str):
            try:
                parsed = json.loads(json_input)
            except json.JSONDecodeError as e:
                return jsonify({'error': f'Invalid JSON: {str(e)}'}), 400
        else:
            parsed = json_input

        parser = JsonParserService()
        schema = parser.parse_schema(parsed)
        sample_data = parser.extract_sample(parsed, max_rows=5)
        stats = parser.get_stats(parsed)

        return jsonify({
            'schema': schema,
            'sample_data': sample_data,
            'stats': stats
        })

    except Exception as e:
        logger.error(f"Error parsing JSON: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/parse-json-file', methods=['POST'])
def parse_json_file():
    """Parse an uploaded JSON file"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        content = file.read().decode('utf-8')
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as e:
            return jsonify({'error': f'Invalid JSON file: {str(e)}'}), 400

        parser = JsonParserService()
        schema = parser.parse_schema(parsed)
        sample_data = parser.extract_sample(parsed, max_rows=5)
        stats = parser.get_stats(parsed)

        return jsonify({
            'schema': schema,
            'sample_data': sample_data,
            'stats': stats,
            'raw_json': content[:50000]  # First 50K chars for preview
        })

    except Exception as e:
        logger.error(f"Error parsing JSON file: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/scan-lakehouse-directory', methods=['POST'])
def scan_lakehouse_directory():
    """Scan multiple JSON files from Fabric Lakehouse and merge schemas"""
    try:
        data = request.get_json()

        workspace_id = data.get('workspace_id')
        lakehouse_name = data.get('lakehouse_name')
        path = data.get('path')
        max_files = data.get('max_files', 50)
        sample_size = data.get('sample_size', 10)
        recursive = data.get('recursive', False)

        if not workspace_id or not lakehouse_name or not path:
            return jsonify({'error': 'workspace_id, lakehouse_name, and path are required'}), 400

        # Look up lakehouse ID
        lakehouse_id = _lookup_lakehouse_id(workspace_id, lakehouse_name)
        if not lakehouse_id:
            return jsonify({'error': f'Lakehouse "{lakehouse_name}" not found in workspace'}), 404

        # Scan directory
        scanner = LakehouseScanner(workspace_id)
        success, result = scanner.scan_directory(
            lakehouse_id=lakehouse_id,
            path=path,
            max_files=max_files,
            sample_size=sample_size,
            recursive=recursive
        )

        if not success:
            return jsonify({'error': result}), 500

        return jsonify(result)

    except Exception as e:
        logger.error(f"Error scanning lakehouse directory: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/list-lakehouses', methods=['POST'])
def list_lakehouses():
    """List all lakehouses in a workspace"""
    try:
        data = request.get_json()
        workspace_id = data.get('workspace_id')

        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400

        deployer = FabricDeployService(workspace_id=workspace_id)
        success, items = deployer.list_items(item_type='Lakehouse')

        if not success:
            return jsonify({'error': items}), 500

        lakehouses = [
            {
                'id': item.get('id'),
                'displayName': item.get('displayName'),
                'description': item.get('description', '')
            }
            for item in items
        ]

        return jsonify({'lakehouses': lakehouses})

    except Exception as e:
        logger.error(f"Error listing lakehouses: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/list-lakehouse-folders', methods=['POST'])
def list_lakehouse_folders():
    """List folders in a lakehouse path"""
    try:
        data = request.get_json()
        workspace_id = data.get('workspace_id')
        lakehouse_name = data.get('lakehouse_name')
        path = data.get('path', 'Files')

        if not workspace_id or not lakehouse_name:
            return jsonify({'error': 'workspace_id and lakehouse_name are required'}), 400

        # Look up lakehouse ID
        lakehouse_id = _lookup_lakehouse_id(workspace_id, lakehouse_name)
        if not lakehouse_id:
            return jsonify({'error': f'Lakehouse "{lakehouse_name}" not found'}), 404

        scanner = LakehouseScanner(workspace_id)
        success, folders = scanner.list_folders(lakehouse_id, path)

        if not success:
            return jsonify({'error': 'Failed to list folders'}), 500

        return jsonify({'folders': folders})

    except Exception as e:
        logger.error(f"Error listing lakehouse folders: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/ai-scan-lakehouse', methods=['POST'])
def ai_scan_lakehouse():
    """
    AI-powered lakehouse scanning - scans files, merges schemas,
    and uses Claude AI to provide intelligent field recommendations
    """
    try:
        data = request.get_json()

        workspace_id = data.get('workspace_id')
        lakehouse_name = data.get('lakehouse_name')
        path = data.get('path')
        max_files = data.get('max_files', 50)
        sample_size = data.get('sample_size', 10)
        recursive = data.get('recursive', False)
        api_key = data.get('api_key')  # Claude API key

        if not workspace_id or not lakehouse_name or not path:
            return jsonify({'error': 'workspace_id, lakehouse_name, and path are required'}), 400

        if not api_key:
            return jsonify({'error': 'Claude API key is required for AI analysis'}), 400

        # Step 1: Scan lakehouse directory
        logger.info(f"AI Scan: Step 1 - Scanning lakehouse directory")
        lakehouse_id = _lookup_lakehouse_id(workspace_id, lakehouse_name)
        if not lakehouse_id:
            return jsonify({'error': f'Lakehouse "{lakehouse_name}" not found'}), 404

        scanner = LakehouseScanner(workspace_id)
        scan_success, scan_result = scanner.scan_directory(
            lakehouse_id=lakehouse_id,
            path=path,
            max_files=max_files,
            sample_size=sample_size,
            recursive=recursive
        )

        if not scan_success:
            return jsonify({'error': f'Scan failed: {scan_result}'}), 500

        # Step 2: AI Analysis
        logger.info(f"AI Scan: Step 2 - Analyzing with Claude AI")
        analyzer = AILakehouseAnalyzer(api_key)

        ai_success, ai_result = analyzer.analyze_schema(
            merged_schema=scan_result['schema'],
            sample_data=scan_result['sample'],
            files_scanned=scan_result.get('files_scanned', []),
            stats=scan_result['stats']
        )

        if not ai_success:
            # Fallback: return scan results without AI enhancement
            logger.warning(f"AI analysis failed: {ai_result}. Returning basic scan results.")
            return jsonify({
                'schema': scan_result['schema'],
                'sample': scan_result['sample'],
                'stats': scan_result['stats'],
                'ai_enabled': False,
                'ai_error': ai_result
            })

        # Step 3: Generate summary
        summary = analyzer.generate_summary(ai_result.get('ai_insights', {}))

        # Return AI-enhanced results
        return jsonify({
            'schema': ai_result['schema'],  # AI-enhanced schema
            'sample': scan_result['sample'],
            'stats': ai_result['stats'],
            'ai_insights': ai_result['ai_insights'],
            'ai_summary': summary,
            'ai_enabled': True,
            'files_scanned': scan_result.get('files_scanned', [])
        })

    except Exception as e:
        logger.error(f"Error in AI lakehouse scan: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/generate-notebook', methods=['POST'])
def generate_notebook():
    """Generate a Fabric PySpark notebook based on user selections"""
    try:
        data = request.get_json()

        source_path = data.get('source_path', '')
        source_type = data.get('source_type', 'abfss')  # abfss, lakehouse, http
        target_schema = data.get('target_schema', 'dbo')
        target_table = data.get('target_table', '')
        load_mode = data.get('load_mode', 'overwrite')  # overwrite, append, merge
        merge_keys = data.get('merge_keys', [])
        selected_columns = data.get('selected_columns', [])
        notebook_name = data.get('notebook_name', 'json_loader')
        multiline = data.get('multiline', True)
        is_array = data.get('is_array', False)

        if not target_table:
            return jsonify({'error': 'Target table name is required'}), 400
        if not selected_columns:
            return jsonify({'error': 'At least one column must be selected'}), 400

        generator = NotebookGenerator()
        notebook = generator.generate(
            source_path=source_path,
            source_type=source_type,
            target_schema=target_schema,
            target_table=target_table,
            load_mode=load_mode,
            merge_keys=merge_keys,
            selected_columns=selected_columns,
            notebook_name=notebook_name,
            multiline=multiline,
            is_array=is_array
        )

        return jsonify({
            'notebook': notebook,
            'notebook_name': f'{notebook_name}.ipynb'
        })

    except Exception as e:
        logger.error(f"Error generating notebook: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/download-notebook', methods=['POST'])
def download_notebook():
    """Download the generated notebook as .ipynb file"""
    try:
        data = request.get_json()
        notebook = data.get('notebook')  # Pre-built notebook dict (optional)
        notebook_name = data.get('notebook_name', 'json_loader')

        # If notebook wasn't provided, generate it from config fields
        if not notebook:
            selected_columns = data.get('selected_columns', [])
            if not selected_columns:
                return jsonify({'error': 'No notebook data and no selected columns provided'}), 400

            # Look up lakehouse ID if lakehouse_name is provided
            lakehouse_name = data.get('lakehouse_name', '')
            workspace_id = data.get('workspace_id', '')
            lakehouse_id = ''
            if lakehouse_name and workspace_id:
                lakehouse_id = _lookup_lakehouse_id(workspace_id, lakehouse_name)
                logger.info(f"Lakehouse lookup: '{lakehouse_name}' -> '{lakehouse_id}'")

            healed_cells = data.get('healed_cells')  # [{title, code}, ...] from AI healing / manual edits
            nb_gen = NotebookGenerator()
            notebook = nb_gen.generate(
                source_path=data.get('source_path', ''),
                source_type=data.get('source_type', 'lakehouse'),
                target_schema=data.get('target_schema', 'dbo'),
                target_table=data.get('target_table', ''),
                load_mode=data.get('load_mode', 'overwrite'),
                merge_keys=data.get('merge_keys', []),
                selected_columns=selected_columns,
                notebook_name=notebook_name,
                multiline=data.get('multiline', True),
                is_array=data.get('is_array', False),
                lakehouse_id=lakehouse_id,
                lakehouse_name=lakehouse_name,
                workspace_id=workspace_id,
                override_cells=healed_cells,
            )
            if healed_cells:
                logger.info(f"Downloading notebook '{notebook_name}' with {len(healed_cells)} healed/edited cells")
            else:
                logger.info(f"Generated notebook '{notebook_name}' with {len(selected_columns)} columns for download")

        # Ensure .ipynb extension
        if not notebook_name.endswith('.ipynb'):
            notebook_name = f'{notebook_name}.ipynb'

        # Write to temp file
        tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.ipynb', delete=False)
        json.dump(notebook, tmp, indent=2)
        tmp.close()

        return send_file(
            tmp.name,
            as_attachment=True,
            download_name=notebook_name,
            mimetype='application/json'
        )

    except Exception as e:
        logger.error(f"Error downloading notebook: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/preview-code', methods=['POST'])
def preview_code():
    """Return just the PySpark code (not full notebook) for preview"""
    try:
        data = request.get_json()

        generator = NotebookGenerator()
        cells = generator.generate_cells(
            source_path=data.get('source_path', ''),
            source_type=data.get('source_type', 'abfss'),
            target_schema=data.get('target_schema', 'dbo'),
            target_table=data.get('target_table', ''),
            load_mode=data.get('load_mode', 'overwrite'),
            merge_keys=data.get('merge_keys', []),
            selected_columns=data.get('selected_columns', []),
            multiline=data.get('multiline', True),
            is_array=data.get('is_array', False)
        )

        return jsonify({'cells': cells})

    except Exception as e:
        logger.error(f"Error generating preview: {e}")
        return jsonify({'error': str(e)}), 500


# ---- Pipeline Generation ----

@api_bp.route('/generate-pipeline', methods=['POST'])
def generate_pipeline():
    """Generate a Fabric Data Pipeline definition"""
    try:
        data = request.get_json()

        notebook_name = data.get('notebook_name', 'json_loader')
        notebook_id = data.get('notebook_id', '')
        pipeline_name = data.get('pipeline_name', 'json_etl_pipeline')
        parameters = data.get('parameters', {})
        schedule = data.get('schedule')

        gen = PipelineGenerator()
        pipeline_def = gen.generate(
            notebook_name=notebook_name,
            notebook_id=notebook_id,
            parameters=parameters,
            pipeline_name=pipeline_name,
            schedule=schedule
        )

        schedule_def = None
        if schedule:
            schedule_def = gen.generate_schedule(
                interval=schedule.get('interval', 1),
                frequency=schedule.get('frequency', 'Day'),
                start_time=schedule.get('start_time')
            )

        return jsonify({
            'pipeline': pipeline_def,
            'schedule': schedule_def,
            'pipeline_name': f'{pipeline_name}'
        })

    except Exception as e:
        logger.error(f"Error generating pipeline: {e}")
        return jsonify({'error': str(e)}), 500


# ---- Fabric Workspace/Deploy ----

@api_bp.route('/fabric/workspaces', methods=['GET'])
def list_workspaces():
    """List available Fabric workspaces"""
    try:
        deploy = FabricDeployService()
        success, result = deploy.list_workspaces()
        if success:
            return jsonify({'workspaces': result})
        return jsonify({'error': result}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/fabric/test', methods=['POST'])
def test_fabric_connection():
    """Test connection to Fabric workspace"""
    try:
        data = request.get_json()
        workspace_id = data.get('workspace_id', os.getenv('FABRIC_WORKSPACE_ID', ''))

        deploy = FabricDeployService(workspace_id=workspace_id)
        success, message = deploy.test_connection()
        return jsonify({'success': success, 'message': message})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@api_bp.route('/fabric/items', methods=['POST'])
def list_fabric_items():
    """List items in a Fabric workspace"""
    try:
        data = request.get_json()
        workspace_id = data.get('workspace_id', os.getenv('FABRIC_WORKSPACE_ID', ''))
        item_type = data.get('item_type')

        deploy = FabricDeployService(workspace_id=workspace_id)
        success, result = deploy.list_items(item_type=item_type)
        if success:
            return jsonify({'items': result})
        return jsonify({'error': result}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/fabric/deploy', methods=['POST'])
def deploy_to_fabric():
    """Deploy notebook + pipeline to Fabric workspace"""
    try:
        data = request.get_json()

        workspace_id = data.get('workspace_id', os.getenv('FABRIC_WORKSPACE_ID', ''))
        do_deploy_notebook = data.get('deploy_notebook', True)
        do_deploy_pipeline = data.get('deploy_pipeline', True)

        notebook_name = data.get('notebook_name', 'json_loader')
        pipeline_name = data.get('pipeline_name', 'json_etl_pipeline')
        notebook_data = data.get('notebook')  # Pre-built notebook dict (optional)

        if not workspace_id:
            return jsonify({'error': 'Workspace ID is required'}), 400

        # If notebook_data wasn't provided, generate it from the config fields
        nb_gen = NotebookGenerator()
        healed_cells = data.get('healed_cells')  # [{title, code}, ...] from AI healing / manual edits
        if not notebook_data:
            selected_columns = data.get('selected_columns', [])
            if not selected_columns:
                return jsonify({'error': 'No selected columns — cannot generate notebook'}), 400

            # Look up lakehouse ID for default lakehouse attachment
            lakehouse_name = data.get('lakehouse_name', '')
            lakehouse_id = ''
            if lakehouse_name:
                lakehouse_id = _lookup_lakehouse_id(workspace_id, lakehouse_name)
                logger.info(f"Lakehouse lookup for deploy: '{lakehouse_name}' -> '{lakehouse_id}'")

            notebook_data = nb_gen.generate(
                source_path=data.get('source_path', ''),
                source_type=data.get('source_type', 'lakehouse'),
                target_schema=data.get('target_schema', 'dbo'),
                target_table=data.get('target_table', ''),
                load_mode=data.get('load_mode', 'overwrite'),
                merge_keys=data.get('merge_keys', []),
                selected_columns=selected_columns,
                notebook_name=notebook_name,
                multiline=data.get('multiline', True),
                is_array=data.get('is_array', False),
                lakehouse_id=lakehouse_id,
                lakehouse_name=lakehouse_name,
                workspace_id=workspace_id,
                override_cells=healed_cells,
            )
            if healed_cells:
                logger.info(f"Deploying notebook '{notebook_name}' with {len(healed_cells)} healed/edited cells")
            else:
                logger.info(f"Generated notebook '{notebook_name}' with {len(selected_columns)} columns for deploy")

        deployer = FabricDeployService(workspace_id=workspace_id)
        results = {'notebook': None, 'pipeline': None}

        # Deploy notebook
        if do_deploy_notebook:
            nb_definition = nb_gen.generate_fabric_definition(notebook_data)
            success, result = deployer.create_notebook(
                notebook_name, nb_definition,
                'Auto-generated JSON-to-Fabric ETL notebook'
            )
            results['notebook'] = {
                'success': success,
                'message': f'Notebook deployed: {result}' if success else result,
                'item_id': result if success else ''
            }

        # Deploy pipeline
        if do_deploy_pipeline:
            notebook_item_id = (results.get('notebook') or {}).get('item_id', '')
            pipe_gen = PipelineGenerator()
            pipeline_data = pipe_gen.generate(
                notebook_name=notebook_name,
                notebook_id=notebook_item_id,
                parameters={},
                pipeline_name=pipeline_name,
                schedule=data.get('schedule'),
            )
            pipe_definition = pipe_gen.generate_fabric_definition(pipeline_data)
            success, result = deployer.create_pipeline(
                pipeline_name, pipe_definition,
                f'ETL pipeline for {notebook_name}'
            )
            results['pipeline'] = {
                'success': success,
                'message': f'Pipeline deployed: {result}' if success else result,
                'item_id': result if success else ''
            }

        # Check if anything was actually deployed
        nb_ok = results['notebook'] and results['notebook'].get('success')
        pipe_ok = results['pipeline'] and results['pipeline'].get('success')
        if not nb_ok and not pipe_ok:
            nb_msg = (results['notebook'] or {}).get('message', 'Not attempted')
            pipe_msg = (results['pipeline'] or {}).get('message', 'Not attempted')
            return jsonify({
                'error': f'Deployment failed. Notebook: {nb_msg}. Pipeline: {pipe_msg}',
                **results
            }), 500

        return jsonify(results)

    except Exception as e:
        logger.error(f"Error deploying to Fabric: {e}")
        return jsonify({'error': str(e)}), 500


# ================================================================
# Claude AI Chat Endpoints
# ================================================================

def _get_claude_service(api_key=None):
    """Create ClaudeChatService from provided key or env."""
    key = api_key or os.getenv('ANTHROPIC_API_KEY', '')
    base_url = os.getenv('ANTHROPIC_BASE_URL')
    if not key:
        return None
    return ClaudeChatService(api_key=key, base_url=base_url)


@api_bp.route('/ai/test', methods=['POST'])
def test_claude():
    """Test Claude API connection."""
    data = request.get_json() or {}
    api_key = data.get('api_key')
    svc = _get_claude_service(api_key)
    if not svc:
        return jsonify({'success': False, 'error': 'No API key provided. Set ANTHROPIC_API_KEY or pass api_key.'}), 400
    success, message = svc.test_connection()
    if success:
        return jsonify({'success': True, 'message': message})
    return jsonify({'success': False, 'error': message}), 500


@api_bp.route('/ai/chat', methods=['POST'])
def ai_chat():
    """Conversational chat with Claude, with optional app context and notebook cell editing."""
    try:
        data = request.get_json()
        messages = data.get('messages', [])
        context = data.get('context')  # optional app state
        api_key = data.get('api_key')
        cells = data.get('cells')  # optional notebook cells for editing

        if not messages:
            return jsonify({'error': 'No messages provided'}), 400

        svc = _get_claude_service(api_key)
        if not svc:
            return jsonify({'error': 'No API key. Set ANTHROPIC_API_KEY or pass api_key.'}), 400

        result = svc.chat(messages, context=context, cells=cells)
        return jsonify(result)  # {"reply": str, "cell_edits": list|None}

    except Exception as e:
        logger.error(f"AI chat error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/ai/suggest-columns', methods=['POST'])
def ai_suggest_columns():
    """Ask Claude to recommend columns for a use case."""
    try:
        data = request.get_json()
        schema_summary = data.get('schema_summary', '')
        use_case = data.get('use_case', '')
        api_key = data.get('api_key')

        svc = _get_claude_service(api_key)
        if not svc:
            return jsonify({'error': 'No API key'}), 400

        result = svc.suggest_columns(schema_summary, use_case)
        return jsonify({'suggestion': result})

    except Exception as e:
        logger.error(f"AI suggest error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/ai/explain-cell', methods=['POST'])
def ai_explain_cell():
    """Ask Claude to explain a PySpark cell."""
    try:
        data = request.get_json()
        cell_code = data.get('code', '')
        cell_title = data.get('title', '')
        api_key = data.get('api_key')

        svc = _get_claude_service(api_key)
        if not svc:
            return jsonify({'error': 'No API key'}), 400

        explanation = svc.explain_cell(cell_code, cell_title)
        return jsonify({'explanation': explanation})

    except Exception as e:
        logger.error(f"AI explain error: {e}")
        return jsonify({'error': str(e)}), 500


# ================================================================
# Pre-flight Validation (Static checks before execution)
# ================================================================

def _run_preflight_validation(cells, context=None):
    """
    Run static rule-based validation on notebook cells and config.
    Catches issues that AI review alone cannot detect:
    - Invalid/empty source paths
    - Missing table names  
    - Bad path formats (local paths, backslashes)
    - T-SQL types in PySpark code
    - Placeholder values
    """
    issues = []
    ctx = context or {}

    # --- Config-level checks ---
    source_path = ctx.get('source_path', '')
    if not source_path or source_path.strip() == '':
        issues.append({
            'severity': 'error',
            'cell': 'Config',
            'message': 'Source path is empty. spark.read.json() will fail at runtime.',
        })
    else:
        sp = source_path.strip()
        # Local Windows/Mac paths won't work on Fabric
        if '\\' in sp:
            issues.append({
                'severity': 'error',
                'cell': 'Config',
                'message': f'Source path uses backslashes ("{sp}"). Fabric requires forward slashes (Files/raw/data.json or abfss://).',
            })
        if sp.lower().startswith(('c:', 'd:', 'e:', '/users/', '/home/')):
            issues.append({
                'severity': 'error',
                'cell': 'Config',
                'message': f'Source path "{sp}" looks like a local file path. Must be a Fabric Lakehouse path.',
            })
        # Placeholder detection
        placeholders = ['{source_path}', '<path>', 'your_path', 'example', 'TODO', 'REPLACE']
        if any(ph in sp.lower() for ph in [p.lower() for p in placeholders]):
            issues.append({
                'severity': 'error',
                'cell': 'Config',
                'message': f'Source path "{sp}" appears to be a placeholder value.',
            })

    target_table = ctx.get('target_table', '')
    if not target_table or target_table.strip() == '':
        issues.append({
            'severity': 'warning',
            'cell': 'Config',
            'message': 'Target table name is empty. CREATE TABLE / write will fail.',
        })

    target_schema = ctx.get('target_schema', '')
    if not target_schema or target_schema.strip() == '':
        issues.append({
            'severity': 'warning',
            'cell': 'Config',
            'message': 'Target schema is empty.',
        })

    if ctx.get('load_mode') == 'merge':
        merge_keys = ctx.get('merge_keys', [])
        if not merge_keys:
            issues.append({
                'severity': 'error',
                'cell': 'Config',
                'message': 'Load mode is "merge" but no merge keys defined. MERGE statement will fail.',
            })

    # --- Cell-level checks ---
    import re
    for i, cell in enumerate(cells or []):
        code = cell.get('code', '')
        title = cell.get('title', f'Cell {i + 1}')

        if not code.strip():
            continue  # Skip empty / markdown cells

        # Check for empty source_path in code
        if re.search(r'source_path\s*=\s*["\'][\s]*["\']', code):
            issues.append({
                'severity': 'error',
                'cell': f'[{i + 1}] {title}',
                'message': 'source_path is set to an empty string in the cell code.',
            })

        # Check backslashes in path strings
        path_match = re.search(r'source_path\s*=\s*["\'](.+?)["\']', code)
        if path_match:
            path_val = path_match.group(1)
            if '\\' in path_val:
                issues.append({
                    'severity': 'error',
                    'cell': f'[{i + 1}] {title}',
                    'message': f'Path in code uses backslashes: "{path_val}". Use forward slashes on Fabric.',
                })
            if path_val.lower().startswith(('c:', 'd:', '/users/')):
                issues.append({
                    'severity': 'error',
                    'cell': f'[{i + 1}] {title}',
                    'message': f'Path "{path_val}" is a local path. Will not work on Fabric Spark.',
                })

        # Check for T-SQL types
        tsql_types = re.findall(r'\b(NVARCHAR|DATETIME2|BIT|MONEY|UNIQUEIDENTIFIER|NCHAR|TINYINT)\b', code, re.IGNORECASE)
        if tsql_types:
            issues.append({
                'severity': 'error',
                'cell': f'[{i + 1}] {title}',
                'message': f'T-SQL types found: {", ".join(set(t.upper() for t in tsql_types))}. Use Spark SQL types instead.',
            })

        # Check for square brackets in SQL
        if re.search(r'\[(?![\d])\w+\]', code) and 'import' not in code:
            issues.append({
                'severity': 'warning',
                'cell': f'[{i + 1}] {title}',
                'message': 'Square brackets [column] detected. Spark SQL uses `backticks`.',
            })

        # Check for .synapsesql() on Lakehouse
        if '.synapsesql(' in code:
            issues.append({
                'severity': 'error',
                'cell': f'[{i + 1}] {title}',
                'message': '.synapsesql() is only available on Warehouse. Lakehouse needs .format("delta").saveAsTable().',
            })

    return issues


@api_bp.route('/ai/preflight-check', methods=['POST'])
def preflight_check():
    """Run static pre-flight validation on cells and config (no AI, instant)."""
    try:
        data = request.get_json()
        cells = data.get('cells', [])
        context = data.get('context', {})
        issues = _run_preflight_validation(cells, context)
        return jsonify({
            'issues': issues,
            'has_errors': any(i['severity'] == 'error' for i in issues),
            'has_warnings': any(i['severity'] == 'warning' for i in issues),
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ================================================================
# Self-Healing Notebook Endpoints
# ================================================================

@api_bp.route('/ai/test-fabric-connection', methods=['POST'])
def test_fabric_livy_connection():
    """
    Test Fabric connection: verify token, workspace, lakehouse, and Livy availability.
    """
    try:
        data = request.get_json()
        workspace_id = data.get('workspace_id', '')
        lakehouse_id = data.get('lakehouse_id', '')

        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400

        healer = NotebookHealer(
            workspace_id=workspace_id,
            api_key_claude='dummy',  # Not needed for connection test
            lakehouse_id=lakehouse_id,
        )
        result = healer.test_connection()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Test connection error: {e}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/ai/heal-notebook', methods=['POST'])
def heal_notebook():
    """
    Self-healing notebook execution.
    Sends each cell to Fabric for execution, catches errors,
    uses AI to auto-fix, and retries until the full notebook works.
    """
    try:
        data = request.get_json()
        cells = data.get('cells', [])
        context = data.get('context', {})
        api_key = data.get('api_key')
        workspace_id = data.get('workspace_id', os.getenv('FABRIC_WORKSPACE_ID', ''))
        lakehouse_id = data.get('lakehouse_id', '')
        warehouse_id = data.get('warehouse_id', '')
        mode = data.get('mode', 'auto')  # 'livy', 'run', 'review', 'auto'

        if not cells:
            return jsonify({'error': 'No cells provided'}), 400

        # Require Claude API key
        claude_key = api_key or os.getenv('ANTHROPIC_API_KEY', '')
        if not claude_key:
            return jsonify({'error': 'No API key. Set ANTHROPIC_API_KEY or pass api_key.'}), 400

        base_url = os.getenv('ANTHROPIC_BASE_URL')

        # Run static pre-flight validation first
        preflight_issues = _run_preflight_validation(cells, context)

        # Build progress events list (collected synchronously)
        progress_events = []

        def on_progress(event):
            progress_events.append(event)

        # Inject preflight warnings as initial events
        for issue in preflight_issues:
            on_progress({
                'type': 'preflight_warn',
                'message': f"⚠️ Pre-flight: {issue['message']}",
                'cell': issue.get('cell'),
                'severity': issue.get('severity', 'warning'),
            })

        if mode == 'review' or not workspace_id:
            # AI review only (no Fabric execution)
            healer = NotebookHealer(
                workspace_id=workspace_id or 'none',
                api_key_claude=claude_key,
                lakehouse_id=lakehouse_id,
                warehouse_id=warehouse_id,
                base_url=base_url,
            )
            result = healer._heal_via_ai_review_only(
                cells, context=context, progress_callback=on_progress,
            )
        elif mode == 'livy' or mode == 'auto':
            # Try Livy cell-by-cell execution on Fabric Spark
            if not workspace_id:
                return jsonify({'error': 'workspace_id is required for Fabric execution mode'}), 400
            if not lakehouse_id:
                return jsonify({'error': 'lakehouse_id is required for Fabric execution mode'}), 400

            healer = NotebookHealer(
                workspace_id=workspace_id,
                api_key_claude=claude_key,
                lakehouse_id=lakehouse_id,
                warehouse_id=warehouse_id,
                base_url=base_url,
            )
            result = healer.heal_notebook_via_livy(
                cells, context=context, progress_callback=on_progress,
            )
        else:
            return jsonify({'error': f'Invalid mode: {mode}'}), 400

        # Include preflight issues in result
        result['preflight_issues'] = preflight_issues
        result['events'] = progress_events
        return jsonify(result)

    except Exception as e:
        logger.error(f"Heal notebook error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/ai/heal-notebook-stream', methods=['POST'])
def heal_notebook_stream():
    """
    SSE streaming version of heal-notebook.
    Streams each cell result as it completes so the frontend can render incrementally.
    Events:
      - init:          {total_cells, mode}
      - cell_start:    {index, title}
      - cell_complete:  {index, title, status, code, original_code, healed, output, execution_time_s, ...}
      - complete:       {success, summary, total_time_s, passed, failed, healed}
      - error:          {message}
    """
    data = request.get_json()
    cells = data.get('cells', [])
    context = data.get('context', {})
    api_key = data.get('api_key')
    workspace_id = data.get('workspace_id', os.getenv('FABRIC_WORKSPACE_ID', ''))
    lakehouse_id = data.get('lakehouse_id', '')
    warehouse_id = data.get('warehouse_id', '')
    mode = data.get('mode', 'auto')

    if not cells:
        def err_gen():
            yield f"data: {json.dumps({'type': 'error', 'message': 'No cells provided'})}\n\n"
        return Response(stream_with_context(err_gen()), mimetype='text/event-stream')

    claude_key = api_key or os.getenv('ANTHROPIC_API_KEY', '')
    if not claude_key:
        def err_gen():
            yield f"data: {json.dumps({'type': 'error', 'message': 'No API key.'})}\n\n"
        return Response(stream_with_context(err_gen()), mimetype='text/event-stream')

    base_url = os.getenv('ANTHROPIC_BASE_URL')

    def generate():
        import queue
        import threading

        event_queue = queue.Queue()

        def on_progress(event):
            event_queue.put(event)

        # Run preflight
        preflight_issues = _run_preflight_validation(cells, context)
        for issue in preflight_issues:
            yield f"data: {json.dumps({'type': 'preflight_warn', 'message': issue['message'], 'severity': issue.get('severity', 'warning')})}\n\n"

        total = len(cells)
        use_review = (mode == 'review' or not workspace_id)
        actual_mode = 'review_only' if use_review else 'livy'

        yield f"data: {json.dumps({'type': 'init', 'total_cells': total, 'mode': actual_mode})}\n\n"

        healer = NotebookHealer(
            workspace_id=workspace_id or 'none',
            api_key_claude=claude_key,
            lakehouse_id=lakehouse_id,
            warehouse_id=warehouse_id,
            base_url=base_url,
        )

        final_result = [None]

        def run_healer():
            try:
                if use_review:
                    result = healer._heal_via_ai_review_only(cells, context=context, progress_callback=on_progress)
                else:
                    if not workspace_id or not lakehouse_id:
                        event_queue.put({'type': 'error', 'message': 'workspace_id and lakehouse_id required'})
                        event_queue.put(None)
                        return
                    result = healer.heal_notebook_via_livy(cells, context=context, progress_callback=on_progress)
                final_result[0] = result
            except Exception as exc:
                logger.error(f"Streaming heal error: {exc}")
                event_queue.put({'type': 'error', 'message': str(exc)})
            finally:
                event_queue.put(None)  # sentinel

        thread = threading.Thread(target=run_healer, daemon=True)
        thread.start()

        # Stream events as they arrive — cell_complete events carry full cell data
        while True:
            try:
                event = event_queue.get(timeout=600)  # 10-min timeout
            except queue.Empty:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Timeout waiting for healer'})}\n\n"
                break

            if event is None:
                break

            yield f"data: {json.dumps(event)}\n\n"

        # Send final summary from the completed result
        if final_result[0]:
            result = final_result[0]
            yield f"data: {json.dumps({'type': 'done', 'success': result.get('success', False), 'summary': result.get('summary', ''), 'total_time_s': result.get('total_time_s', 0), 'passed': result.get('passed', 0), 'failed': result.get('failed', 0), 'healed': result.get('healed', 0), 'mode': result.get('mode', actual_mode)})}\n\n"

    return Response(stream_with_context(generate()), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@api_bp.route('/ai/review-notebook', methods=['POST'])
def review_notebook():
    """
    AI-only review of notebook cells (no execution).
    Reviews each cell for potential issues and suggests fixes.
    """
    try:
        data = request.get_json()
        cells = data.get('cells', [])
        context = data.get('context', {})
        api_key = data.get('api_key')

        if not cells:
            return jsonify({'error': 'No cells provided'}), 400

        claude_key = api_key or os.getenv('ANTHROPIC_API_KEY', '')
        if not claude_key:
            return jsonify({'error': 'No API key. Set ANTHROPIC_API_KEY or pass api_key.'}), 400

        base_url = os.getenv('ANTHROPIC_BASE_URL')
        reviewer = NotebookReviewer(api_key=claude_key, base_url=base_url)
        result = reviewer.review_notebook(cells, context=context)

        return jsonify(result)

    except Exception as e:
        logger.error(f"Review notebook error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/ai/apply-fixes', methods=['POST'])
def apply_fixes():
    """
    Apply AI-suggested fixes to notebook cells and return healed cells.
    """
    try:
        data = request.get_json()
        original_cells = data.get('cells', [])
        review_result = data.get('review_result', {})

        if not original_cells or not review_result:
            return jsonify({'error': 'Missing cells or review_result'}), 400

        claude_key = data.get('api_key') or os.getenv('ANTHROPIC_API_KEY', '')
        if not claude_key:
            return jsonify({'error': 'No API key'}), 400

        reviewer = NotebookReviewer(api_key=claude_key)
        healed_cells = reviewer.apply_fixes(original_cells, review_result)

        return jsonify({'cells': healed_cells})

    except Exception as e:
        logger.error(f"Apply fixes error: {e}")
        return jsonify({'error': str(e)}), 500


# ================================================================
# Universal JSON Loader Configuration Generator
# ================================================================

@api_bp.route('/universal-loader/generate-config', methods=['POST'])
def generate_universal_loader_config():
    """
    Generate a Universal JSON Loader configuration from parsed schema.
    """
    try:
        data = request.get_json()

        config_name = data.get('config_name', 'new_config')
        source_path = data.get('source_path', '')
        target_table = data.get('target_table', '')
        target_schema = data.get('target_schema', 'dbo')
        selected_columns = data.get('selected_columns', [])
        load_mode = data.get('load_mode', 'overwrite')
        merge_keys = data.get('merge_keys', [])
        is_array = data.get('is_array', False)
        multiline = data.get('multiline', True)
        where_clause = data.get('where_clause')
        enabled = data.get('enabled', True)
        schedule_frequency = data.get('schedule_frequency', 'manual')

        if not config_name or not source_path or not target_table:
            return jsonify({'error': 'config_name, source_path, and target_table are required'}), 400

        if not selected_columns:
            return jsonify({'error': 'At least one column must be selected'}), 400

        service = UniversalLoaderConfigService()

        config = service.generate_config(
            config_name=config_name,
            source_path=source_path,
            target_table=target_table,
            selected_columns=selected_columns,
            load_mode=load_mode,
            merge_keys=merge_keys if merge_keys else None,
            target_schema=target_schema,
            is_array=is_array,
            multiline=multiline,
            where_clause=where_clause,
            enabled=enabled,
            schedule_frequency=schedule_frequency,
        )

        # Validate the generated config
        is_valid, errors = service.validate_config(config)
        if not is_valid:
            return jsonify({'error': 'Config validation failed', 'validation_errors': errors}), 400

        return jsonify({
            'config': config,
            'config_name': config_name
        })

    except Exception as e:
        logger.error(f"Error generating universal loader config: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/universal-loader/preview-transform', methods=['POST'])
def preview_universal_loader_transform():
    """
    Preview how data will look after transformation based on column mappings.
    """
    try:
        data = request.get_json()

        sample_data = data.get('sample_data')
        column_mapping = data.get('column_mapping', [])
        is_array = data.get('is_array', False)

        if not sample_data or not column_mapping:
            return jsonify({'error': 'sample_data and column_mapping are required'}), 400

        service = UniversalLoaderConfigService()
        transformed = service.preview_data_transform(sample_data, column_mapping, is_array)

        return jsonify({
            'preview': transformed,
            'row_count': len(transformed)
        })

    except Exception as e:
        logger.error(f"Error previewing transform: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/universal-loader/generate-config-file', methods=['POST'])
def generate_universal_loader_config_file():
    """
    Generate a complete loader_configs.json file with multiple configurations.
    Can merge with existing config file.
    """
    try:
        data = request.get_json()

        new_configs = data.get('configurations', [])
        existing_config_file = data.get('existing_config_file')  # Optional

        if not new_configs:
            return jsonify({'error': 'No configurations provided'}), 400

        service = UniversalLoaderConfigService()

        # Validate all configs
        all_valid = True
        all_errors = []
        for config in new_configs:
            is_valid, errors = service.validate_config(config)
            if not is_valid:
                all_valid = False
                all_errors.append({
                    'config_name': config.get('config_name', 'unknown'),
                    'errors': errors
                })

        if not all_valid:
            return jsonify({'error': 'Some configurations are invalid', 'validation_errors': all_errors}), 400

        # Merge with existing if provided
        if existing_config_file:
            config_file = service.merge_configs(existing_config_file, new_configs)
        else:
            config_file = service.generate_multi_config_file(new_configs)

        return jsonify({
            'config_file': config_file,
            'config_count': len(config_file['configurations'])
        })

    except Exception as e:
        logger.error(f"Error generating config file: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/universal-loader/test-config', methods=['POST'])
def test_universal_loader_config():
    """
    Generate test PySpark code for a configuration.
    """
    try:
        data = request.get_json()
        config = data.get('config')

        if not config:
            return jsonify({'error': 'No configuration provided'}), 400

        service = UniversalLoaderConfigService()

        # Validate first
        is_valid, errors = service.validate_config(config)
        if not is_valid:
            return jsonify({'error': 'Config validation failed', 'validation_errors': errors}), 400

        test_code = service.generate_test_notebook_cell(config)

        return jsonify({
            'test_code': test_code,
            'config_name': config.get('config_name', 'test')
        })

    except Exception as e:
        logger.error(f"Error generating test code: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/universal-loader/download-config', methods=['POST'])
def download_universal_loader_config():
    """
    Download loader_configs.json file.
    """
    try:
        data = request.get_json()
        config_file = data.get('config_file')
        filename = data.get('filename', 'loader_configs.json')

        if not config_file:
            return jsonify({'error': 'No config_file provided'}), 400

        # Write to temp file
        tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        json.dump(config_file, tmp, indent=2)
        tmp.close()

        return send_file(
            tmp.name,
            as_attachment=True,
            download_name=filename,
            mimetype='application/json'
        )

    except Exception as e:
        logger.error(f"Error downloading config: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/universal-loader/deploy-config', methods=['POST'])
def deploy_universal_loader_config():
    """
    Deploy loader_configs.json directly to Fabric Lakehouse.
    Uploads to Files/configs/loader_configs.json
    """
    try:
        data = request.get_json()

        config_file = data.get('config_file')
        workspace_id = data.get('workspace_id', os.getenv('FABRIC_WORKSPACE_ID', ''))
        lakehouse_name = data.get('lakehouse_name', '')
        target_path = data.get('target_path', 'Files/configs/loader_configs.json')

        if not config_file:
            return jsonify({'error': 'No config_file provided'}), 400

        if not workspace_id:
            return jsonify({'error': 'Workspace ID is required'}), 400

        if not lakehouse_name:
            return jsonify({'error': 'Lakehouse name is required'}), 400

        # Look up lakehouse ID
        lakehouse_id = _lookup_lakehouse_id(workspace_id, lakehouse_name)
        if not lakehouse_id:
            return jsonify({'error': f'Lakehouse "{lakehouse_name}" not found in workspace'}), 404

        # Deploy to Fabric
        deployer = FabricDeployService(workspace_id=workspace_id)

        # Convert config to JSON string
        config_json = json.dumps(config_file, indent=2)

        # Upload to Lakehouse Files
        # Note: This uses the Fabric API to upload files
        success, result = deployer.upload_file_to_lakehouse(
            lakehouse_id=lakehouse_id,
            file_path=target_path,
            content=config_json
        )

        if success:
            return jsonify({
                'success': True,
                'message': f'Config deployed to {lakehouse_name}/{target_path}',
                'lakehouse_id': lakehouse_id,
                'path': target_path
            })
        else:
            return jsonify({'error': result}), 500

    except Exception as e:
        logger.error(f"Error deploying config: {e}")
        return jsonify({'error': str(e)}), 500


# ---- Warehouse Config Management ----

@api_bp.route('/warehouse-config/save', methods=['POST'])
def save_warehouse_config():
    """Save a configuration to Fabric Warehouse tables"""
    try:
        data = request.get_json()

        # Get warehouse connection string from request or environment
        connection_string = data.get('connection_string')
        if not connection_string:
            return jsonify({'error': 'Warehouse connection string is required'}), 400

        config_data = data.get('config')
        if not config_data:
            return jsonify({'error': 'Configuration data is required'}), 400

        # Initialize service
        service = WarehouseConfigService(connection_string)

        # Save configuration
        success, message, config_id = service.save_config(config_data)

        if success:
            return jsonify({
                'success': True,
                'message': message,
                'config_id': config_id
            })
        else:
            return jsonify({'error': message}), 400

    except Exception as e:
        logger.error(f"Error saving warehouse config: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/warehouse-config/list', methods=['POST'])
def list_warehouse_configs():
    """List all configurations from Fabric Warehouse"""
    try:
        data = request.get_json()

        connection_string = data.get('connection_string')
        if not connection_string:
            return jsonify({'error': 'Warehouse connection string is required'}), 400

        service = WarehouseConfigService(connection_string)
        success, message, configs = service.list_configs()

        if success:
            return jsonify({
                'success': True,
                'configs': configs
            })
        else:
            return jsonify({'error': message}), 500

    except Exception as e:
        logger.error(f"Error listing warehouse configs: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/warehouse-config/get/<config_name>', methods=['POST'])
def get_warehouse_config(config_name):
    """Get a specific configuration from Fabric Warehouse"""
    try:
        data = request.get_json()

        connection_string = data.get('connection_string')
        if not connection_string:
            return jsonify({'error': 'Warehouse connection string is required'}), 400

        service = WarehouseConfigService(connection_string)
        success, message, config = service.get_config(config_name)

        if success:
            return jsonify({
                'success': True,
                'config': config
            })
        else:
            return jsonify({'error': message}), 404

    except Exception as e:
        logger.error(f"Error getting warehouse config: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/warehouse-config/delete/<config_name>', methods=['POST'])
def delete_warehouse_config(config_name):
    """Delete a configuration from Fabric Warehouse"""
    try:
        data = request.get_json()

        connection_string = data.get('connection_string')
        if not connection_string:
            return jsonify({'error': 'Warehouse connection string is required'}), 400

        service = WarehouseConfigService(connection_string)
        success, message = service.delete_config(config_name)

        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({'error': message}), 404

    except Exception as e:
        logger.error(f"Error deleting warehouse config: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/warehouse-config/generate-sql', methods=['POST'])
def generate_warehouse_sql():
    """Generate SQL script for a configuration (without saving)"""
    try:
        data = request.get_json()

        config_data = data.get('config')
        if not config_data:
            return jsonify({'error': 'Configuration data is required'}), 400

        config_id = data.get('config_id')  # Optional
        schema = data.get('schema', 'Config')  # Schema name for config tables

        # Generate SQL script
        sql_script = WarehouseConfigService.generate_sql_script(config_data, config_id, schema)

        return jsonify({
            'success': True,
            'sql': sql_script
        })

    except Exception as e:
        logger.error(f"Error generating SQL: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/warehouse-config/deploy-to-lakehouse', methods=['POST'])
def deploy_config_to_lakehouse():
    """Deploy configuration to lakehouse using Spark SQL execution"""
    try:
        data = request.get_json()

        config_data = data.get('config')
        workspace_id = data.get('workspace_id')
        lakehouse_id = data.get('lakehouse_id')
        schema = data.get('schema', 'Config')

        if not config_data:
            return jsonify({'error': 'Configuration data is required'}), 400
        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400
        if not lakehouse_id:
            return jsonify({'error': 'lakehouse_id is required'}), 400

        config_name = config_data.get('config_name', 'UNNAMED')

        # Generate SQL script with unique config_id and specified schema
        sql_script = WarehouseConfigService.generate_sql_script(config_data, None, schema)

        # Return SQL for manual execution (most reliable approach for Fabric Lakehouse)
        return jsonify({
            'success': True,
            'message': f"✓ SQL script generated for '{config_name}'. Copy the SQL below and run it in a Fabric Lakehouse notebook to insert the configuration into {schema}.json_loader_configs and {schema}.json_loader_column_mappings tables.",
            'sql': sql_script,
            'instruction': f"1. Open a notebook in your lakehouse '{lakehouse_id}'\n2. Copy and paste the SQL below\n3. Run all cells to insert the configuration"
        })

    except Exception as e:
        logger.error(f"Error deploying config to lakehouse: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/fabric/warehouses', methods=['POST'])
def list_warehouses():
    """List warehouses in a workspace"""
    try:
        data = request.get_json()
        workspace_id = data.get('workspace_id')

        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400

        deploy = FabricDeployService(workspace_id=workspace_id)
        success, result = deploy.list_items(item_type='Warehouse')

        if success:
            return jsonify({
                'success': True,
                'warehouses': result
            })
        else:
            return jsonify({'error': result}), 500

    except Exception as e:
        logger.error(f"Error listing warehouses: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/fabric/warehouse-schemas', methods=['POST'])
def list_warehouse_schemas():
    """List schemas in a warehouse (using SQL endpoint)"""
    try:
        data = request.get_json()
        connection_string = data.get('connection_string')

        if not connection_string:
            return jsonify({'error': 'connection_string is required'}), 400

        # Query to get schemas
        import pyodbc
        try:
            with pyodbc.connect(connection_string, timeout=10) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT DISTINCT schema_name
                    FROM information_schema.schemata
                    WHERE schema_name NOT IN ('sys', 'INFORMATION_SCHEMA')
                    ORDER BY schema_name
                """)

                schemas = [row[0] for row in cursor.fetchall()]

                return jsonify({
                    'success': True,
                    'schemas': schemas
                })
        except Exception as db_error:
            logger.error(f"Database error: {db_error}")
            return jsonify({'error': f'Database connection failed: {str(db_error)}'}), 500

    except Exception as e:
        logger.error(f"Error listing schemas: {e}")
        return jsonify({'error': str(e)}), 500
