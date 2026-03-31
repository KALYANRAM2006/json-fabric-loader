"""
AI-Powered Lakehouse Schema Analyzer
Uses Claude AI to analyze JSON schemas and provide intelligent recommendations
"""

import json
import logging
from typing import Dict, List, Any, Tuple
from .claude_chat import ClaudeChatService

logger = logging.getLogger(__name__)


class AILakehouseAnalyzer:
    """Service to analyze lakehouse schemas using Claude AI"""

    def __init__(self, api_key: str):
        self.claude = ClaudeChatService(api_key)

    def analyze_schema(
        self,
        merged_schema: List[Dict],
        sample_data: Any,
        files_scanned: List[str],
        stats: Dict
    ) -> Tuple[bool, Dict]:
        """
        Use AI to analyze merged schema and provide intelligent insights.

        Args:
            merged_schema: Merged schema tree from multiple files
            sample_data: Sample data object
            files_scanned: List of files that were scanned
            stats: Statistics about the scan

        Returns:
            (success, result) where result contains AI-enhanced schema
        """
        try:
            # Build context for AI
            context = self._build_analysis_context(
                merged_schema, sample_data, files_scanned, stats
            )

            # Create AI prompt
            prompt = self._create_analysis_prompt(context)

            # Call Claude AI
            logger.info("Sending schema to Claude AI for analysis...")
            messages = [{'role': 'user', 'content': prompt}]

            response = self.claude.chat(messages, context={})

            if not response.get('success'):
                logger.error(f"AI analysis failed: {response.get('error')}")
                return False, "AI analysis failed"

            # Parse AI response
            ai_message = response.get('message', '')
            analysis = self._parse_ai_response(ai_message)

            # Enhance schema with AI insights
            enhanced_schema = self._enhance_schema_with_ai(
                merged_schema, analysis
            )

            result = {
                'schema': enhanced_schema,
                'ai_insights': analysis,
                'original_schema': merged_schema,
                'stats': stats
            }

            return True, result

        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            return False, str(e)

    def _build_analysis_context(
        self,
        schema: List[Dict],
        sample: Any,
        files: List[str],
        stats: Dict
    ) -> Dict:
        """Build context information for AI analysis"""
        # Flatten schema to simple field list
        fields = self._flatten_schema(schema)

        return {
            'total_fields': len(fields),
            'files_scanned': len(files),
            'sample_files': files[:5],  # First 5 file names
            'field_list': fields[:50],  # First 50 fields to avoid token limits
            'sample_data': json.dumps(sample, default=str)[:2000],  # First 2K chars
            'stats': stats
        }

    def _flatten_schema(self, schema: List[Dict], prefix: str = '') -> List[Dict]:
        """Flatten nested schema into list of field paths"""
        fields = []

        for node in schema:
            path = f"{prefix}.{node['name']}" if prefix else node['name']

            field_info = {
                'path': path,
                'name': node['name'],
                'type': node.get('type', 'unknown'),
                'spark_type': node.get('spark_type', 'StringType'),
                'is_array': node.get('is_array', False),
                'sample_value': str(node.get('sample_value', ''))[:100]
            }

            fields.append(field_info)

            # Recursively process children
            if node.get('children'):
                child_fields = self._flatten_schema(node['children'], path)
                fields.extend(child_fields)

        return fields

    def _create_analysis_prompt(self, context: Dict) -> str:
        """Create prompt for Claude AI"""
        return f"""Analyze this JSON schema from a Microsoft Fabric Lakehouse and provide intelligent recommendations.

**Context:**
- Total fields found: {context['total_fields']}
- Files scanned: {context['files_scanned']}
- Sample files: {', '.join(context['sample_files'])}

**Fields Found:**
{json.dumps(context['field_list'], indent=2)}

**Sample Data:**
```json
{context['sample_data']}
```

**Your Task:**
1. Categorize fields into logical groups (e.g., "Identifiers", "Timestamps", "Metrics", "Metadata")
2. Identify which fields are likely:
   - Required (appear in all records)
   - Optional (appear in some records)
   - Metadata (technical fields like IDs, timestamps)
   - Business data (actual data fields)
3. Recommend which fields to include in the data warehouse table
4. Provide brief descriptions for key fields
5. Identify any potential data quality issues

**Output Format (JSON):**
```json
{{
  "field_categories": {{
    "Identifiers": ["field1", "field2"],
    "Timestamps": ["field3"],
    "Metrics": ["field4", "field5"],
    "Arrays": ["field6"]
  }},
  "recommendations": {{
    "essential_fields": ["field1", "field3", "field4"],
    "optional_fields": ["field2", "field5"],
    "skip_fields": ["field6"]
  }},
  "field_descriptions": {{
    "field1": "Unique conversation identifier",
    "field3": "Conversation start timestamp"
  }},
  "insights": [
    "This appears to be conversation/call data",
    "Contains quality metrics (MOS scores)",
    "Has nested arrays that need explosion"
  ],
  "warnings": [
    "divisionIds is an array - needs special handling",
    "Some timestamps may be nullable"
  ]
}}
```

Analyze and respond with ONLY valid JSON."""

    def _parse_ai_response(self, ai_message: str) -> Dict:
        """Parse AI response into structured data"""
        try:
            # Extract JSON from response (Claude might wrap it in markdown)
            json_start = ai_message.find('{')
            json_end = ai_message.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = ai_message[json_start:json_end]
                return json.loads(json_str)
            else:
                # Fallback: return basic structure
                return {
                    'field_categories': {},
                    'recommendations': {},
                    'field_descriptions': {},
                    'insights': [ai_message[:200]],
                    'warnings': []
                }

        except Exception as e:
            logger.warning(f"Could not parse AI response as JSON: {e}")
            return {
                'field_categories': {},
                'recommendations': {},
                'field_descriptions': {},
                'insights': [ai_message[:200]],
                'warnings': []
            }

    def _enhance_schema_with_ai(
        self,
        schema: List[Dict],
        analysis: Dict
    ) -> List[Dict]:
        """
        Enhance schema tree with AI insights.
        Adds: categories, recommendations, descriptions
        """
        enhanced = []

        recommendations = analysis.get('recommendations', {})
        descriptions = analysis.get('field_descriptions', {})
        essential = set(recommendations.get('essential_fields', []))
        optional = set(recommendations.get('optional_fields', []))
        skip = set(recommendations.get('skip_fields', []))

        for node in schema:
            enhanced_node = dict(node)

            # Add AI metadata
            field_path = node.get('path', '')
            field_name = node.get('name', '')

            # Check if field is in any recommendation category
            if field_path in essential or field_name in essential:
                enhanced_node['ai_recommendation'] = 'essential'
                enhanced_node['selected'] = True  # Auto-select essential fields
            elif field_path in optional or field_name in optional:
                enhanced_node['ai_recommendation'] = 'optional'
                enhanced_node['selected'] = False
            elif field_path in skip or field_name in skip:
                enhanced_node['ai_recommendation'] = 'skip'
                enhanced_node['selected'] = False
            else:
                enhanced_node['ai_recommendation'] = 'neutral'
                enhanced_node['selected'] = True  # Default to selected

            # Add AI description if available
            if field_path in descriptions:
                enhanced_node['ai_description'] = descriptions[field_path]
            elif field_name in descriptions:
                enhanced_node['ai_description'] = descriptions[field_name]

            # Recursively enhance children
            if node.get('children'):
                enhanced_node['children'] = self._enhance_schema_with_ai(
                    node['children'], analysis
                )

            enhanced.append(enhanced_node)

        return enhanced

    def generate_summary(self, analysis: Dict) -> str:
        """Generate human-readable summary of AI analysis"""
        insights = analysis.get('insights', [])
        warnings = analysis.get('warnings', [])
        recommendations = analysis.get('recommendations', {})

        summary = "## AI Analysis Summary\n\n"

        if insights:
            summary += "**Key Insights:**\n"
            for insight in insights:
                summary += f"- {insight}\n"
            summary += "\n"

        essential_count = len(recommendations.get('essential_fields', []))
        optional_count = len(recommendations.get('optional_fields', []))

        summary += f"**Recommendations:**\n"
        summary += f"- {essential_count} essential fields (auto-selected)\n"
        summary += f"- {optional_count} optional fields (review as needed)\n\n"

        if warnings:
            summary += "**⚠️ Warnings:**\n"
            for warning in warnings:
                summary += f"- {warning}\n"

        return summary
