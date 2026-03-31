"""
AI-Powered Notebook Reviewer (Self-Healing)
Reviews each PySpark notebook cell for issues and auto-generates fixes.
"""

import json
import logging
from anthropic import Anthropic

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-4-5"
MAX_TOKENS = 4096

REVIEW_SYSTEM_PROMPT = """You are an expert PySpark / Spark SQL code reviewer for Microsoft Fabric notebooks.

Your job is to review each notebook cell and:
1. Detect syntax errors, type mismatches, or runtime issues
2. Check SQL compatibility (must be Spark SQL, NOT T-SQL)
3. Verify PySpark API usage is correct
4. Check data type handling (arrays, structs, nested types)
5. Ensure Fabric Warehouse/Lakehouse compatibility
6. **CRITICALLY CHECK** source_path, target_table, target_schema values — are they valid?
7. **VALIDATE file paths** — will spark.read.json(source_path) actually find the file?

PATH VALIDATION RULES (VERY IMPORTANT):
- Fabric Lakehouse paths MUST start with: 'Files/', 'Tables/', 'abfss://', or '/lakehouse/default/'
- Paths like 'C:\\', 'D:\\', '/Users/', '/home/' are LOCAL paths and WILL FAIL on Fabric
- Paths with backslashes (\\) WILL FAIL — Fabric uses forward slashes only
- If source_path looks suspicious, non-standard, or unlikely to exist → flag as WARNING
- If source_path contains placeholder text like 'example', 'test', 'sample', 'your_' → flag as WARNING
- If a cell defines source_path = "some_value" and that value doesn't look like a valid Fabric Lakehouse path, flag it
- Empty source_path ("") is an ERROR — spark.read.json("") will throw FileNotFoundException
- For the Parameters cell: Check ALL variable values, not just syntax

KNOWN ISSUE PATTERNS TO CHECK:
- [brackets] in SQL → must use `backticks` or no quoting in Spark SQL
- T-SQL types (DATETIME2, NVARCHAR, BIT) → must use Spark types (TIMESTAMP, STRING, BOOLEAN)
- .synapsesql() only works in Warehouse-attached notebooks, not Lakehouse
- ARRAY<ARRAY<T>> requires flatten() before concat_ws()
- ARRAY<STRUCT> requires to_json(), not cast(StringType())
- Missing imports (col, concat_ws, flatten, to_json, etc.)
- Line continuation issues (backslash must be last char on line)
- f-string brace escaping issues in generated code
- Schema evolution: ALTER TABLE ADD COLUMN syntax varies by engine

When you find a suspicious source_path, generate fixed_code that adds a path validation check:
```python
import os
if not source_path or source_path.strip() == '':
    raise ValueError('source_path is empty!')
# Check if path is accessible
try:
    _check = spark.read.text(source_path).limit(1).collect()
except Exception as e:
    raise FileNotFoundError(f'Cannot read source_path={source_path}: {e}')
```

For each cell, respond with EXACTLY this JSON (no markdown, no code fences):
{
  "status": "pass" | "warn" | "fail",
  "issues": [
    {
      "severity": "error" | "warning" | "info",
      "message": "Brief description of the issue",
      "line": "the problematic code snippet (optional)",
      "fix": "the corrected code snippet (optional)"
    }
  ],
  "fixed_code": "complete corrected cell code if any fixes needed, or null if no fixes",
  "summary": "One sentence summary"
}
"""


class NotebookReviewer:
    """AI-powered notebook cell reviewer with auto-fix capabilities."""

    def __init__(self, api_key, base_url=None):
        kwargs = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = Anthropic(**kwargs)

    def review_cell(self, cell_code, cell_title="", cell_index=0, context=None):
        """
        Review a single PySpark cell and return issues + auto-fix.

        Args:
            cell_code: the Python/PySpark code string
            cell_title: descriptive title of the cell
            cell_index: position in notebook (0-based)
            context: dict with target_schema, target_table, selected_columns, etc.

        Returns:
            dict: { status, issues, fixed_code, summary }
        """
        try:
            prompt = f"Review this PySpark notebook cell:\n\n"
            prompt += f"**Cell [{cell_index + 1}]: {cell_title}**\n"
            prompt += f"```python\n{cell_code}\n```\n\n"

            if context:
                prompt += "**Context:**\n"
                if context.get('target_schema'):
                    prompt += f"- Target: {context['target_schema']}.{context.get('target_table', '?')}\n"
                if context.get('load_mode'):
                    prompt += f"- Load mode: {context['load_mode']}\n"
                if context.get('selected_columns'):
                    cols = context['selected_columns']
                    prompt += f"- Columns ({len(cols)}): {', '.join(c.get('alias', c.get('name', '?')) for c in cols[:10])}\n"
                    types = set(c.get('fabric_type', '?') for c in cols)
                    prompt += f"- Fabric types in use: {', '.join(types)}\n"
                prompt += "\n"

            prompt += "Respond with the JSON review object only. No markdown fences."

            msg = self.client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=REVIEW_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )

            raw = msg.content[0].text.strip()

            # Try to extract JSON from response
            result = self._parse_json_response(raw)
            result['cell_index'] = cell_index
            result['cell_title'] = cell_title
            return result

        except Exception as e:
            logger.error(f"Review cell [{cell_index}] error: {e}")
            return {
                'cell_index': cell_index,
                'cell_title': cell_title,
                'status': 'error',
                'issues': [{'severity': 'error', 'message': f'Review failed: {str(e)}'}],
                'fixed_code': None,
                'summary': f'Could not review: {str(e)}'
            }

    def review_notebook(self, cells, context=None):
        """
        Review all cells in a notebook and return consolidated results.

        Args:
            cells: list of { title, code } dicts from NotebookGenerator.generate_cells()
            context: dict with target info

        Returns:
            dict: {
                overall_status: pass|warn|fail,
                cells: [ { cell_index, cell_title, status, issues, fixed_code, summary } ],
                auto_fixed_cells: [ { index, title, original_code, fixed_code } ],
                summary: str
            }
        """
        results = []
        auto_fixed = []

        for i, cell in enumerate(cells):
            result = self.review_cell(
                cell_code=cell.get('code', ''),
                cell_title=cell.get('title', f'Cell {i + 1}'),
                cell_index=i,
                context=context
            )
            results.append(result)

            if result.get('fixed_code') and result['status'] in ('warn', 'fail'):
                auto_fixed.append({
                    'index': i,
                    'title': cell.get('title', ''),
                    'original_code': cell.get('code', ''),
                    'fixed_code': result['fixed_code']
                })

        # Determine overall status
        statuses = [r.get('status', 'pass') for r in results]
        if 'fail' in statuses or 'error' in statuses:
            overall = 'fail'
        elif 'warn' in statuses:
            overall = 'warn'
        else:
            overall = 'pass'

        # Build summary counts
        total_issues = sum(len(r.get('issues', [])) for r in results)
        errors = sum(1 for r in results for i in r.get('issues', []) if i.get('severity') == 'error')
        warnings = sum(1 for r in results for i in r.get('issues', []) if i.get('severity') == 'warning')

        if overall == 'pass':
            summary_text = f"✅ All {len(cells)} cells passed review — no issues found."
        else:
            summary_text = (
                f"Found {total_issues} issue(s) across {len(cells)} cells: "
                f"{errors} error(s), {warnings} warning(s). "
                f"{len(auto_fixed)} cell(s) auto-fixed."
            )

        return {
            'overall_status': overall,
            'cells': results,
            'auto_fixed_cells': auto_fixed,
            'total_issues': total_issues,
            'errors': errors,
            'warnings': warnings,
            'summary': summary_text
        }

    def apply_fixes(self, original_cells, review_result):
        """
        Apply auto-fixes from a review result to produce healed cells.

        Args:
            original_cells: list of { title, code } dicts
            review_result: output from review_notebook()

        Returns:
            list: new cells with fixes applied
        """
        healed = []
        fix_map = {f['index']: f['fixed_code'] for f in review_result.get('auto_fixed_cells', [])}

        for i, cell in enumerate(original_cells):
            if i in fix_map and fix_map[i]:
                healed.append({
                    'title': cell['title'],
                    'code': fix_map[i],
                    'healed': True,
                    'original_code': cell['code']
                })
            else:
                healed.append({
                    'title': cell['title'],
                    'code': cell['code'],
                    'healed': False
                })

        return healed

    def _parse_json_response(self, raw):
        """Parse JSON from Claude response, handling markdown fences."""
        # Strip markdown code fences if present
        text = raw.strip()
        if text.startswith('```'):
            lines = text.split('\n')
            # Remove first and last lines (fences)
            lines = [l for l in lines if not l.strip().startswith('```')]
            text = '\n'.join(lines)

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON within the text
            start = text.find('{')
            end = text.rfind('}')
            if start != -1 and end != -1:
                try:
                    return json.loads(text[start:end + 1])
                except json.JSONDecodeError:
                    pass

            # Fallback
            return {
                'status': 'warn',
                'issues': [{'severity': 'warning', 'message': 'Could not parse AI review response'}],
                'fixed_code': None,
                'summary': raw[:200]
            }
