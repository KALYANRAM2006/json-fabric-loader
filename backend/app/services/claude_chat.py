"""
Claude AI Chat Service for JSON-to-Fabric Pipeline Builder
Provides contextual AI assistance throughout the pipeline building process.
"""

import json
import re
import logging
from anthropic import Anthropic

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-4-5"
MAX_TOKENS = 4096

SYSTEM_PROMPT = """You are an expert AI assistant embedded in the **JSON -> Fabric Pipeline Builder** application.
This tool helps users:
1. Parse JSON files and explore their schema
2. Select which columns/fields to extract
3. Configure a PySpark notebook that reads JSON from a Fabric Lakehouse,
   flattens/casts columns, and writes to a Fabric Data Warehouse table
4. Deploy the notebook + pipeline to Microsoft Fabric via REST API

You have deep knowledge of:
- JSON structure, nesting, arrays, and data types
- Apache Spark / PySpark (DataFrame API, spark.read.json, explode, schema evolution)
- Microsoft Fabric (Lakehouses, Warehouses, Notebooks, Pipelines, REST API)
- SQL (CREATE TABLE, ALTER TABLE ADD COLUMN, MERGE, INSERT)
- Data engineering best practices (partitioning, incremental loads, merge keys, SCD)

When the user provides context about their current schema, selected columns, or configuration,
use that context to give specific, actionable advice. Keep answers concise and practical.
Use code snippets when helpful. Format with markdown.

If the user asks about something outside the scope of this tool, briefly answer if you can,
but gently redirect to the pipeline-building workflow.

## EDITING NOTEBOOK CELLS

You can DIRECTLY EDIT the PySpark notebook cells when the user asks you to. The notebook cells
are provided in the context below. When the user asks you to change, fix, add, or modify cell code:

1. Write your explanation/reply as normal
2. Then include a CELL_EDITS block at the END of your reply using this EXACT format:

<<<CELL_EDITS>>>
[
  {"cell_index": 0, "new_code": "# full replacement code for cell 1"},
  {"cell_index": 2, "new_code": "# full replacement code for cell 3"}
]
<<<END_CELL_EDITS>>>

Rules for cell edits:
- cell_index is 0-based (cell 1 = index 0, cell 2 = index 1, etc.)
- new_code must be the COMPLETE cell code (not a diff/patch)
- You can edit multiple cells in one response
- Only include CELL_EDITS when the user asks you to modify/change/fix/update cells
- For questions or explanations, just reply normally without CELL_EDITS
- Always explain WHAT you changed and WHY before the CELL_EDITS block
- To ADD a new cell, use cell_index = -1 and include a "title" field
- Make sure the code is valid PySpark for Microsoft Fabric (use backticks not square brackets, Spark types not T-SQL types)
"""


class ClaudeChatService:
    def __init__(self, api_key, base_url=None):
        kwargs = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = Anthropic(**kwargs)

    def test_connection(self):
        """Test Claude API connectivity."""
        try:
            msg = self.client.messages.create(
                model=MODEL,
                max_tokens=30,
                messages=[{"role": "user", "content": "Reply OK"}],
            )
            return True, msg.content[0].text.strip()
        except Exception as e:
            logger.error(f"Claude API test failed: {e}")
            return False, str(e)

    def chat(self, messages, context=None, cells=None):
        """
        Send a conversational chat request to Claude.

        Args:
            messages: list of {"role": "user"|"assistant", "content": "..."}
            context: optional dict with current app state to inject as context
            cells: optional list of notebook cells [{title, code}, ...]
        Returns:
            dict: {"reply": str, "cell_edits": list|None}
        """
        try:
            system = SYSTEM_PROMPT

            # Inject live app context into the system prompt
            if context:
                system += "\n\n--- CURRENT APPLICATION CONTEXT ---\n"
                if context.get("step") is not None:
                    step_labels = {
                        0: "Step 1: JSON Input",
                        1: "Step 2: Select Columns",
                        2: "Step 3: Configure Destination",
                        3: "Step 4: Preview & Deploy",
                    }
                    system += f"Current Step: {step_labels.get(context['step'], context['step'])}\n"

                if context.get("stats"):
                    system += f"JSON Stats: {json.dumps(context['stats'])}\n"

                if context.get("schema_summary"):
                    system += f"Schema Summary (top-level fields): {context['schema_summary']}\n"

                if context.get("selected_columns"):
                    cols = context["selected_columns"]
                    system += f"Selected Columns ({len(cols)} total):\n"
                    for c in cols[:30]:  # limit to first 30
                        system += f"  - {c.get('path', c.get('name', '?'))} ({c.get('spark_type', c.get('type', '?'))})\n"
                    if len(cols) > 30:
                        system += f"  ... and {len(cols) - 30} more\n"

                if context.get("destination"):
                    dest = context["destination"]
                    system += f"Destination Config:\n"
                    system += f"  Source Path: {dest.get('source_path', 'not set')}\n"
                    system += f"  Target Table: {dest.get('target_schema', 'dbo')}.{dest.get('target_table', 'not set')}\n"
                    system += f"  Load Mode: {dest.get('load_mode', 'overwrite')}\n"
                    if dest.get("merge_keys"):
                        system += f"  Merge Keys: {', '.join(dest['merge_keys'])}\n"

            # Inject notebook cells if provided
            if cells:
                system += "\n\n--- CURRENT NOTEBOOK CELLS ---\n"
                system += f"Total cells: {len(cells)}\n\n"
                for i, cell in enumerate(cells):
                    title = cell.get('title', f'Cell {i+1}')
                    code = cell.get('code', '')
                    system += f"=== Cell {i+1} (index {i}): {title} ===\n"
                    system += f"```python\n{code}\n```\n\n"

            msg = self.client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=messages,
            )

            raw_reply = msg.content[0].text

            # Parse cell edits from response if present
            reply_text, cell_edits = self._parse_cell_edits(raw_reply)

            return {"reply": reply_text, "cell_edits": cell_edits}

        except Exception as e:
            logger.error(f"Claude chat error: {e}")
            raise

    @staticmethod
    def _parse_cell_edits(raw_reply):
        """
        Extract CELL_EDITS block from Claude's response.
        Returns (clean_reply_text, cell_edits_list_or_None).
        """
        pattern = r'<<<CELL_EDITS>>>\s*(.*?)\s*<<<END_CELL_EDITS>>>'
        match = re.search(pattern, raw_reply, re.DOTALL)

        if not match:
            return raw_reply, None

        # Remove the CELL_EDITS block from the visible reply
        reply_text = raw_reply[:match.start()].rstrip()

        # Parse the JSON
        try:
            edits_json = match.group(1).strip()
            cell_edits = json.loads(edits_json)
            if not isinstance(cell_edits, list):
                logger.warning("CELL_EDITS is not a list, ignoring")
                return reply_text, None
            # Validate each edit
            valid_edits = []
            for edit in cell_edits:
                if isinstance(edit, dict) and 'cell_index' in edit and 'new_code' in edit:
                    valid_edits.append({
                        'cell_index': int(edit['cell_index']),
                        'new_code': str(edit['new_code']),
                        'title': edit.get('title'),
                    })
            return reply_text, valid_edits if valid_edits else None
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Failed to parse CELL_EDITS JSON: {e}")
            return reply_text, None

    def suggest_columns(self, schema_summary, use_case=""):
        """Given a schema summary, suggest which columns to select."""
        prompt = f"""Given this JSON schema:
{schema_summary}

{f'Use case: {use_case}' if use_case else 'Suggest the most useful columns for a typical analytics data warehouse table.'}

Return a JSON array of recommended column paths with brief reasons. Format:
[{{"path": "field.name", "reason": "Primary key identifier"}}]"""

        msg = self.client.messages.create(
            model=MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text

    def explain_cell(self, cell_code, cell_title=""):
        """Explain what a PySpark notebook cell does."""
        prompt = f"""Explain this PySpark notebook cell in 2-3 sentences. Be specific about what it does to the data.

{f'Cell: {cell_title}' if cell_title else ''}
```python
{cell_code}
```"""

        msg = self.client.messages.create(
            model=MODEL,
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text
