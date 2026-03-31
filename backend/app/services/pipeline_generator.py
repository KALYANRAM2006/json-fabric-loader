"""
Pipeline Generator Service
Builds Fabric Data Pipeline definitions (ADF-compatible JSON)
"""

import json
import base64
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class PipelineGenerator:
    """Generates Fabric Data Pipeline definitions that orchestrate notebook execution"""

    def generate(self, notebook_name, notebook_id=None, parameters=None,
                 pipeline_name='json_etl_pipeline', schedule=None):
        """
        Generate a Fabric Data Pipeline definition.

        Args:
            notebook_name: Name of the notebook to run
            notebook_id: Fabric item ID of the deployed notebook (optional, can be linked later)
            parameters: Dict of pipeline parameters to pass to notebook
            pipeline_name: Name for the pipeline
            schedule: Dict with schedule config: {interval, frequency, start_time}
        """
        if parameters is None:
            parameters = {}

        pipeline_def = {
            'name': pipeline_name,
            'properties': {
                'description': f'Auto-generated pipeline to run {notebook_name}',
                'activities': [
                    self._notebook_activity(notebook_name, notebook_id, parameters)
                ],
                'parameters': self._pipeline_parameters(parameters),
                'annotations': [
                    'auto-generated',
                    'json-fabric-loader',
                    f'generated:{datetime.utcnow().isoformat()}Z'
                ]
            }
        }

        return pipeline_def

    def generate_fabric_definition(self, pipeline_def):
        """
        Convert pipeline definition to Fabric API format (base64 encoded).
        """
        pipeline_json = json.dumps(pipeline_def, indent=2)
        pipeline_b64 = base64.b64encode(pipeline_json.encode('utf-8')).decode('utf-8')

        return {
            'format': 'json',
            'parts': [
                {
                    'path': 'pipeline-content.json',
                    'payload': pipeline_b64,
                    'payloadType': 'InlineBase64'
                }
            ]
        }

    def generate_schedule(self, interval=1, frequency='Day', start_time=None):
        """Generate a schedule trigger definition"""
        if start_time is None:
            start_time = '2026-01-01T06:00:00Z'

        return {
            'type': 'ScheduleTrigger',
            'properties': {
                'runtimeState': 'Stopped',  # User enables when ready
                'pipelines': [],
                'typeProperties': {
                    'recurrence': {
                        'frequency': frequency,  # Minute, Hour, Day, Week, Month
                        'interval': interval,
                        'startTime': start_time,
                        'timeZone': 'Pacific Standard Time'
                    }
                }
            }
        }

    def _notebook_activity(self, notebook_name, notebook_id, parameters):
        """Build a Notebook activity for the pipeline"""
        activity = {
            'name': f'Run_{notebook_name}',
            'type': 'TridentNotebook',
            'dependsOn': [],
            'policy': {
                'timeout': '0.12:00:00',
                'retry': 1,
                'retryIntervalInSeconds': 30,
                'secureOutput': False,
                'secureInput': False
            },
            'typeProperties': {
                'notebookId': notebook_id or '',
                'workspaceId': '',  # Will be set during deployment
                'parameters': {}
            }
        }

        # Convert parameters to notebook parameters format
        for key, value in parameters.items():
            param_type = 'string'
            if isinstance(value, bool):
                param_type = 'bool'
            elif isinstance(value, int):
                param_type = 'int'
            elif isinstance(value, float):
                param_type = 'float'

            activity['typeProperties']['parameters'][key] = {
                'value': {
                    'value': f'@pipeline().parameters.{key}',
                    'type': 'Expression'
                },
                'type': param_type
            }

        return activity

    def _pipeline_parameters(self, parameters):
        """Build pipeline parameter definitions"""
        pipe_params = {}
        for key, value in parameters.items():
            param_type = 'String'
            if isinstance(value, bool):
                param_type = 'Bool'
            elif isinstance(value, int):
                param_type = 'Int'
            elif isinstance(value, float):
                param_type = 'Float'

            pipe_params[key] = {
                'type': param_type,
                'defaultValue': value
            }
        return pipe_params
