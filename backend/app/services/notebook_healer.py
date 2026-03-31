"""
Self-Healing Notebook Executor
Deploys notebook to Fabric, executes cell-by-cell via Livy sessions,
catches errors, sends to Claude AI for fixes, and retries until resolved.
"""

import os
import json
import time
import logging
import requests
from anthropic import Anthropic

logger = logging.getLogger(__name__)

FABRIC_API_BASE = 'https://api.fabric.microsoft.com/v1'
MODEL = "claude-sonnet-4-5"
MAX_FIX_ATTEMPTS = 3  # Max retries per cell

HEAL_SYSTEM_PROMPT = """You are an expert PySpark / Spark SQL debugger for Microsoft Fabric notebooks.

You are given a PySpark code cell that FAILED during execution on Fabric Spark.
Your job is to:
1. Analyze the error message and traceback
2. Identify the root cause
3. Return the FIXED code that will run successfully

COMMON FABRIC SPARK ISSUES:
- [brackets] → must use `backticks` in Spark SQL
- T-SQL types (DATETIME2, NVARCHAR, BIT) → use Spark types (TIMESTAMP, STRING, BOOLEAN)
- .synapsesql() not available in Lakehouse → use .format("delta").saveAsTable()
- ARRAY<ARRAY<T>> needs flatten() before concat_ws()
- ARRAY<STRUCT> needs to_json(), not cast
- AnalysisException: Table or view not found → check schema/table names
- PARSE_SYNTAX_ERROR → SQL syntax issues
- DELTA_FAILED_TO_MERGE_FIELDS → schema mismatch, need mergeSchema option
- Missing imports (col, when, lit, concat_ws, flatten, to_json, etc.)
- f-string brace issues in generated code (use {{ }})

RESPOND WITH EXACTLY THIS JSON (no markdown fences):
{
  "diagnosis": "Brief explanation of what went wrong",
  "root_cause": "The specific error category",
  "fixed_code": "The complete corrected cell code",
  "changes_made": ["List of changes applied"]
}
"""


class NotebookHealer:
    """
    Self-healing notebook executor.
    Executes each cell against Fabric Spark, catches errors,
    uses Claude AI to auto-fix, and retries until the full notebook works.
    """

    def __init__(self, workspace_id, api_key_claude, lakehouse_id=None, warehouse_id=None, base_url=None):
        """
        Args:
            workspace_id: Fabric workspace GUID
            api_key_claude: Anthropic API key for Claude
            lakehouse_id: Optional Fabric lakehouse ID for Livy sessions
            warehouse_id: Optional Fabric warehouse ID (target for synapsesql writes)
            base_url: Optional Anthropic base URL (for Azure proxy)
        """
        self.workspace_id = workspace_id
        self.lakehouse_id = lakehouse_id
        self.warehouse_id = warehouse_id
        self._fabric_token = None
        kwargs = {"api_key": api_key_claude}
        if base_url:
            kwargs["base_url"] = base_url
        self.claude = Anthropic(**kwargs)
        self._session_id = None
        self._base_url = base_url

    # ------------------------------------------------------------------
    # Fabric auth
    # ------------------------------------------------------------------
    def _get_fabric_token(self):
        """Get Azure AD token for Fabric API via az CLI (cached)."""
        if self._fabric_token:
            return self._fabric_token
        import subprocess
        az_paths = [
            r"C:\Program Files (x86)\Microsoft SDKs\Azure\CLI2\wbin\az.cmd",
            r"C:\Program Files\Microsoft SDKs\Azure\CLI2\wbin\az.cmd",
        ]
        az_cmd = None
        for p in az_paths:
            if os.path.isfile(p):
                az_cmd = p
                break
        if not az_cmd:
            raise Exception("az.cmd not found. Install Azure CLI.")
        result = subprocess.run(
            [az_cmd, "account", "get-access-token",
             "--resource", "https://api.fabric.microsoft.com"],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            raise Exception(f"az CLI failed: {result.stderr}")
        self._fabric_token = json.loads(result.stdout)['accessToken']
        return self._fabric_token

    def _headers(self):
        return {
            'Authorization': f'Bearer {self._get_fabric_token()}',
            'Content-Type': 'application/json',
        }

    # ------------------------------------------------------------------
    # Livy session management (Fabric Spark)
    # ------------------------------------------------------------------
    def test_connection(self):
        """
        Test Fabric connection: verify token, workspace access, and lakehouse access.
        Returns dict with status info.
        """
        result = {'token': False, 'workspace': False, 'lakehouse': False, 'livy': False, 'errors': []}
        
        # 1. Test token
        try:
            token = self._get_fabric_token()
            result['token'] = True
        except Exception as e:
            result['errors'].append(f'Token: {str(e)}')
            return result
        
        # 2. Test workspace access
        try:
            resp = requests.get(
                f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}',
                headers=self._headers(), timeout=15
            )
            if resp.status_code == 200:
                result['workspace'] = True
                ws_data = resp.json()
                result['workspace_name'] = ws_data.get('displayName', '')
            else:
                result['errors'].append(f'Workspace: HTTP {resp.status_code} — {resp.text[:200]}')
        except Exception as e:
            result['errors'].append(f'Workspace: {str(e)}')
        
        # 3. Test lakehouse access
        if self.lakehouse_id and result['workspace']:
            try:
                resp = requests.get(
                    f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}/lakehouses/{self.lakehouse_id}',
                    headers=self._headers(), timeout=15
                )
                if resp.status_code == 200:
                    result['lakehouse'] = True
                    lh_data = resp.json()
                    result['lakehouse_name'] = lh_data.get('displayName', '')
                else:
                    result['errors'].append(f'Lakehouse: HTTP {resp.status_code} — {resp.text[:200]}')
            except Exception as e:
                result['errors'].append(f'Lakehouse: {str(e)}')
        
        # 4. Test Livy availability (just check endpoint, don't create session)
        if result['lakehouse']:
            try:
                resp = requests.get(
                    f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}'
                    f'/lakehouses/{self.lakehouse_id}/livySessions',
                    headers=self._headers(), timeout=15
                )
                if resp.status_code == 200:
                    result['livy'] = True
                    sessions = resp.json().get('data', resp.json().get('value', []))
                    result['active_sessions'] = len(sessions)
                else:
                    result['errors'].append(f'Livy: HTTP {resp.status_code} — {resp.text[:200]}')
            except Exception as e:
                result['errors'].append(f'Livy: {str(e)}')
        
        return result

    def _create_livy_session(self):
        """Create a Livy Spark session in the Fabric workspace."""
        url = (f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}'
               f'/lakehouses/{self.lakehouse_id}/livySessions')

        payload = {
            'name': 'self-heal-session',
            'kind': 'pyspark',
            'driverMemory': '2g',
            'driverCores': 1,
            'executorMemory': '2g',
            'executorCores': 1,
            'numExecutors': 1,
        }

        logger.info(f"Creating Livy session at: {url}")

        try:
            resp = requests.post(
                url, headers=self._headers(),
                json=payload, timeout=120,
            )
            logger.info(f"Livy create response: {resp.status_code}")
            
            if resp.status_code in (200, 201, 202):
                session = resp.json()
                self._session_id = session.get('id')
                logger.info(f"Livy session created: {self._session_id}")
                self._wait_session_ready()
                return self._session_id
            else:
                error_detail = resp.text[:500]
                logger.error(f"Livy session create failed: {resp.status_code} — {error_detail}")
                raise Exception(f"Livy session create failed ({resp.status_code}): {error_detail}")
        except requests.exceptions.Timeout:
            raise Exception("Livy session creation timed out (120s). Fabric Spark pool may be starting up.")

    def _wait_session_ready(self, timeout=300):
        """Wait for Livy session to reach 'idle' state. Fabric cold start can take 2-4 min."""
        if not self._session_id:
            return
        url = (f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}'
               f'/lakehouses/{self.lakehouse_id}/livySessions/{self._session_id}')
        start = time.time()
        last_state = ''
        while time.time() - start < timeout:
            try:
                resp = requests.get(url, headers=self._headers(), timeout=15)
                if resp.status_code == 200:
                    state = resp.json().get('state', '')
                    if state == 'idle':
                        return
                    if state in ('dead', 'error', 'killed'):
                        raise Exception(f"Session entered {state} state")
            except requests.exceptions.RequestException:
                pass
            time.sleep(3)
        raise Exception("Session timeout")

    def _execute_statement(self, code):
        """
        Execute a PySpark statement in the Livy session.
        Returns (success, output_or_error).
        """
        if not self._session_id:
            raise Exception("No active Livy session")

        url = (f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}'
               f'/lakehouses/{self.lakehouse_id}/livySessions'
               f'/{self._session_id}/statements')

        resp = requests.post(
            url, headers=self._headers(),
            json={'code': code, 'kind': 'pyspark'},
            timeout=30,
        )
        if resp.status_code not in (200, 201):
            return False, f"Submit failed ({resp.status_code}): {resp.text}"

        stmt = resp.json()
        stmt_id = stmt.get('id')

        # Poll until statement completes
        stmt_url = f'{url}/{stmt_id}'
        for _ in range(120):  # 10 min max
            time.sleep(5)
            try:
                r = requests.get(stmt_url, headers=self._headers(), timeout=15)
                if r.status_code != 200:
                    continue
                data = r.json()
                state = data.get('state', '')

                if state == 'available':
                    output = data.get('output', {})
                    status = output.get('status', '')
                    if status == 'ok':
                        text = output.get('data', {}).get('text/plain', '')
                        return True, text
                    else:
                        # Error
                        ename = output.get('ename', '')
                        evalue = output.get('evalue', '')
                        traceback_lines = output.get('traceback', [])
                        error_msg = f"{ename}: {evalue}"
                        if traceback_lines:
                            error_msg += '\n' + '\n'.join(traceback_lines)
                        return False, error_msg

                if state in ('error', 'cancelled'):
                    return False, f"Statement {state}: {data}"
            except Exception as e:
                logger.warning(f"Poll statement error: {e}")
                continue

        return False, "Statement execution timed out"

    def _close_session(self):
        """Close the Livy session."""
        if not self._session_id:
            return
        try:
            url = (f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}'
                   f'/lakehouses/{self.lakehouse_id}/livySessions'
                   f'/{self._session_id}')
            requests.delete(url, headers=self._headers(), timeout=15)
            logger.info(f"Livy session {self._session_id} closed")
        except Exception as e:
            logger.warning(f"Session close error: {e}")
        finally:
            self._session_id = None

    # ------------------------------------------------------------------
    # Notebook Run API (alternative to Livy)
    # ------------------------------------------------------------------
    def _run_notebook_job(self, notebook_item_id):
        """
        Run an already-deployed notebook via Fabric Notebook Job API.
        Returns (success, error_message_or_none).
        """
        url = (f'{FABRIC_API_BASE}/workspaces/{self.workspace_id}'
               f'/items/{notebook_item_id}/jobs/instances'
               f'?jobType=RunNotebook')
        resp = requests.post(url, headers=self._headers(), json={}, timeout=60)

        if resp.status_code == 202:
            location = resp.headers.get('Location', '')
            retry_after = int(resp.headers.get('Retry-After', '10'))
            return self._poll_notebook_job(location, retry_after)
        elif resp.status_code in (200, 201):
            return True, None
        else:
            return False, f"Run failed ({resp.status_code}): {resp.text}"

    def _poll_notebook_job(self, location_url, retry_after=10, max_wait=600):
        """Poll a notebook run job until completion. Returns (success, error)."""
        if not location_url:
            return False, "No location URL for polling"

        start = time.time()
        while time.time() - start < max_wait:
            time.sleep(retry_after)
            try:
                resp = requests.get(location_url, headers=self._headers(), timeout=15)
                if resp.status_code == 200:
                    data = resp.json()
                    status = data.get('status', '')
                    if status in ('Completed', 'Succeeded'):
                        # Check for cell-level errors in failureReason
                        failure = data.get('failureReason')
                        if failure:
                            return False, json.dumps(failure) if isinstance(failure, dict) else str(failure)
                        return True, None
                    elif status in ('Failed', 'Cancelled'):
                        failure = data.get('failureReason', data.get('error', 'Unknown error'))
                        return False, json.dumps(failure) if isinstance(failure, dict) else str(failure)
                elif resp.status_code == 202:
                    continue
            except Exception as e:
                logger.warning(f"Poll notebook job error: {e}")
            retry_after = min(retry_after, 15)

        return False, "Notebook run timed out"

    # ------------------------------------------------------------------
    # Claude AI fix
    # ------------------------------------------------------------------
    def _ai_fix_cell(self, cell_code, error_message, cell_title='', attempt=1):
        """Send failing cell + error to Claude and get a fix."""
        prompt = (
            f"**Cell: {cell_title}** (fix attempt {attempt}/{MAX_FIX_ATTEMPTS})\n\n"
            f"**Code that failed:**\n```python\n{cell_code}\n```\n\n"
            f"**Error from Fabric Spark:**\n```\n{error_message}\n```\n\n"
            f"Analyze the error and return the fixed code as JSON."
        )

        try:
            msg = self.claude.messages.create(
                model=MODEL,
                max_tokens=4096,
                system=HEAL_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = msg.content[0].text.strip()
            result = self._parse_json(raw)
            return result
        except Exception as e:
            logger.error(f"AI fix error: {e}")
            return {
                'diagnosis': f'AI fix failed: {str(e)}',
                'root_cause': 'ai_error',
                'fixed_code': cell_code,  # Return original
                'changes_made': [],
            }

    def _parse_json(self, raw):
        """Parse JSON response from Claude."""
        text = raw.strip()
        if text.startswith('```'):
            lines = text.split('\n')
            lines = [l for l in lines if not l.strip().startswith('```')]
            text = '\n'.join(lines)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find('{')
            end = text.rfind('}')
            if start != -1 and end != -1:
                try:
                    return json.loads(text[start:end + 1])
                except json.JSONDecodeError:
                    pass
            return {
                'diagnosis': 'Could not parse AI response',
                'root_cause': 'parse_error',
                'fixed_code': None,
                'changes_made': [],
            }

    # ------------------------------------------------------------------
    # Main heal loop
    # ------------------------------------------------------------------
    def heal_notebook_via_livy(self, cells, context=None, progress_callback=None):
        """
        Execute cells one-by-one via Livy session, fix failures with AI.

        Args:
            cells: list of {title, code} dicts
            context: optional dict with schema/table info
            progress_callback: optional fn(event_dict) for streaming progress

        Returns:
            {
                success: bool,
                cells: [{index, title, status, code, original_code, attempts, error_history, output, execution_time_s}],
                summary: str
            }
        """
        import time as _time
        results = []
        total = len(cells)
        total_start = _time.time()

        def emit(event):
            if progress_callback:
                progress_callback(event)

        emit({'type': 'start', 'total_cells': total, 'message': 'Starting self-healing execution...'})

        # Create Livy session
        try:
            session_id = self._create_livy_session()
            if not session_id:
                emit({'type': 'warn', 'message': 'Livy unavailable — falling back to AI review only'})
                return self._heal_via_ai_review_only(cells, context, progress_callback)
        except Exception as e:
            emit({'type': 'warn', 'message': f'Livy session failed: {e} — falling back to AI review'})
            return self._heal_via_ai_review_only(cells, context, progress_callback)

        try:
            for i, cell in enumerate(cells):
                cell_title = cell.get('title', f'Cell {i + 1}')
                current_code = cell.get('code', '')
                original_code = current_code
                error_history = []
                status = 'pending'
                cell_output = ''
                cell_start = _time.time()

                emit({'type': 'cell_start', 'index': i, 'title': cell_title,
                      'message': f'Executing cell [{i + 1}/{total}]: {cell_title}'})

                for attempt in range(1, MAX_FIX_ATTEMPTS + 1):
                    emit({'type': 'cell_execute', 'index': i, 'attempt': attempt,
                          'message': f'Attempt {attempt}/{MAX_FIX_ATTEMPTS}'})

                    success, output = self._execute_statement(current_code)

                    if success:
                        status = 'pass'
                        cell_output = output
                        emit({'type': 'cell_pass', 'index': i, 'title': cell_title,
                              'message': f'Cell [{i + 1}] passed', 'output': output[:500]})
                        break
                    else:
                        error_history.append({
                            'attempt': attempt,
                            'error': output[:2000],
                            'code': current_code,
                        })
                        emit({'type': 'cell_error', 'index': i, 'attempt': attempt,
                              'error': output[:500],
                              'message': f'Cell [{i + 1}] failed — sending to AI for fix'})

                        if attempt < MAX_FIX_ATTEMPTS:
                            # AI fix
                            fix = self._ai_fix_cell(current_code, output, cell_title, attempt)
                            if fix.get('fixed_code') and fix['fixed_code'] != current_code:
                                current_code = fix['fixed_code']
                                emit({'type': 'cell_fixed', 'index': i,
                                      'diagnosis': fix.get('diagnosis', ''),
                                      'changes': fix.get('changes_made', []),
                                      'message': f'AI fix applied: {fix.get("diagnosis", "")}'})
                            else:
                                status = 'fail'
                                cell_output = output
                                emit({'type': 'cell_unfixable', 'index': i,
                                      'message': f'AI could not fix cell [{i + 1}]'})
                                break
                        else:
                            status = 'fail'
                            cell_output = output

                cell_elapsed = round(_time.time() - cell_start, 2)
                cell_result = {
                    'index': i,
                    'title': cell_title,
                    'status': status,
                    'code': current_code,
                    'original_code': original_code,
                    'healed': current_code != original_code,
                    'attempts': len(error_history) + (1 if status == 'pass' else 0),
                    'error_history': error_history,
                    'output': cell_output[:5000] if cell_output else '',
                    'execution_time_s': cell_elapsed,
                }
                results.append(cell_result)

                # Emit cell_complete so streaming endpoints can push it immediately
                emit({'type': 'cell_complete', **cell_result})

        finally:
            self._close_session()

        total_elapsed = round(_time.time() - total_start, 2)
        passed = sum(1 for r in results if r['status'] == 'pass')
        failed = sum(1 for r in results if r['status'] == 'fail')
        healed = sum(1 for r in results if r.get('healed'))

        summary = (
            f"Executed {total} cells in {total_elapsed}s: {passed} passed, {failed} failed, "
            f"{healed} auto-healed."
        )
        overall_success = failed == 0

        emit({'type': 'complete', 'success': overall_success, 'summary': summary})

        return {
            'success': overall_success,
            'cells': results,
            'summary': summary,
            'passed': passed,
            'failed': failed,
            'healed': healed,
            'total_time_s': total_elapsed,
            'mode': 'livy',
        }

    def _heal_via_ai_review_only(self, cells, context=None, progress_callback=None):
        """
        Fallback: when Livy/execution isn't available, use Claude to review
        each cell for potential issues and auto-fix proactively.
        """
        from .notebook_reviewer import NotebookReviewer

        def emit(event):
            if progress_callback:
                progress_callback(event)

        reviewer = NotebookReviewer(api_key=self.claude.api_key, base_url=self._base_url)
        results = []
        total = len(cells)

        emit({'type': 'start', 'total_cells': total,
              'message': 'Starting AI review (execution not available)...',
              'mode': 'review_only'})

        for i, cell in enumerate(cells):
            cell_title = cell.get('title', f'Cell {i + 1}')
            current_code = cell.get('code', '')
            original_code = current_code

            emit({'type': 'cell_start', 'index': i, 'title': cell_title,
                  'message': f'AI reviewing cell [{i + 1}/{total}]: {cell_title}'})

            review = reviewer.review_cell(
                cell_code=current_code,
                cell_title=cell_title,
                cell_index=i,
                context=context,
            )

            status = review.get('status', 'pass')
            fixed_code = review.get('fixed_code')

            if status == 'pass':
                emit({'type': 'cell_pass', 'index': i, 'title': cell_title,
                      'message': f'✅ Cell [{i + 1}] looks good'})
            elif fixed_code and fixed_code != current_code:
                current_code = fixed_code
                issues_text = '; '.join(
                    iss.get('message', '') for iss in review.get('issues', [])
                )
                emit({'type': 'cell_fixed', 'index': i,
                      'diagnosis': issues_text,
                      'changes': [iss.get('message', '') for iss in review.get('issues', [])],
                      'message': f'🔧 AI fixed cell [{i + 1}]: {issues_text}'})
                status = 'healed'
            else:
                emit({'type': 'cell_warn', 'index': i,
                      'message': f'⚠️ Cell [{i + 1}] has warnings but no auto-fix available'})

            # Build a formatted output string from the review so the UI always has something to show
            review_issues = review.get('issues', [])
            review_summary = review.get('summary', '')
            output_lines = []
            if status == 'pass' and not review_issues:
                output_lines.append(f'\u2705 Cell [{i + 1}] — No issues found')
            elif status in ('pass', 'healed'):
                output_lines.append(f'\U0001f527 Cell [{i + 1}] — AI reviewed and auto-fixed')
            else:
                output_lines.append(f'\u26a0\ufe0f Cell [{i + 1}] — Issues detected')
            for iss in review_issues:
                sev = iss.get('severity', 'info')
                icon = '\u274c' if sev == 'error' else '\u26a0\ufe0f' if sev == 'warning' else '\u2139\ufe0f'
                output_lines.append(f'  {icon} [{sev.upper()}] {iss.get("message", "")}')
            if review_summary:
                output_lines.append(f'\n{review_summary}')
            formatted_output = '\n'.join(output_lines)

            cell_result = {
                'index': i,
                'title': cell_title,
                'status': 'pass' if status in ('pass', 'healed') else 'warn',
                'code': current_code,
                'original_code': original_code,
                'healed': current_code != original_code,
                'attempts': 1,
                'issues': review_issues,
                'error_history': [],
                'output': formatted_output,
                'execution_time_s': 0,
                'review_summary': review_summary,
            }
            results.append(cell_result)

            # Emit cell_complete so streaming endpoints can push it immediately
            emit({'type': 'cell_complete', **cell_result})

        passed = sum(1 for r in results if r['status'] == 'pass')
        warned = sum(1 for r in results if r['status'] == 'warn')
        healed = sum(1 for r in results if r.get('healed'))

        summary = (
            f"AI reviewed {total} cells: {passed} passed, {warned} warnings, "
            f"{healed} auto-healed."
        )

        emit({'type': 'complete', 'success': warned == 0, 'summary': summary})

        return {
            'success': warned == 0,
            'cells': results,
            'summary': summary,
            'passed': passed,
            'failed': warned,
            'healed': healed,
            'total_time_s': 0,
            'mode': 'review_only',
        }

    # ------------------------------------------------------------------
    # Full heal with Notebook Run API (deploy → run → parse error → fix)
    # ------------------------------------------------------------------
    def heal_notebook_via_run(self, cells, notebook_item_id, generator,
                               config, progress_callback=None):
        """
        Heal by deploying the full notebook, running it, parsing errors,
        fixing cells, and redeploying until the run completes.

        Args:
            cells: list of {title, code} dicts
            notebook_item_id: Fabric item ID of the deployed notebook
            generator: NotebookGenerator instance (for regeneration)
            config: notebook config dict (for regeneration)
            progress_callback: fn(event_dict)

        Returns:
            heal result dict
        """
        from .fabric_deploy import FabricDeployService

        def emit(event):
            if progress_callback:
                progress_callback(event)

        current_cells = [dict(c) for c in cells]  # Deep copy
        deployer = FabricDeployService(workspace_id=self.workspace_id)

        for run_attempt in range(1, MAX_FIX_ATTEMPTS + 1):
            emit({'type': 'run_start', 'attempt': run_attempt,
                  'message': f'Running notebook (attempt {run_attempt}/{MAX_FIX_ATTEMPTS})...'})

            success, error = self._run_notebook_job(notebook_item_id)

            if success:
                emit({'type': 'complete', 'success': True,
                      'summary': f'Notebook executed successfully on attempt {run_attempt}!'})
                return {
                    'success': True,
                    'cells': [{'index': i, 'title': c['title'], 'status': 'pass',
                               'code': c['code'], 'healed': False}
                              for i, c in enumerate(current_cells)],
                    'summary': f'Notebook executed successfully on attempt {run_attempt}.',
                    'attempts': run_attempt,
                }

            # Parse error to identify failing cell
            emit({'type': 'run_error', 'attempt': run_attempt, 'error': str(error)[:500],
                  'message': f'Run failed — analyzing error with AI...'})

            # Send all cells + error to Claude for targeted fix
            fix_result = self._ai_fix_from_run_error(current_cells, error)

            if fix_result.get('cell_index') is not None:
                idx = fix_result['cell_index']
                if 0 <= idx < len(current_cells):
                    old_code = current_cells[idx]['code']
                    new_code = fix_result.get('fixed_code', old_code)
                    if new_code != old_code:
                        current_cells[idx]['code'] = new_code
                        emit({'type': 'cell_fixed', 'index': idx,
                              'diagnosis': fix_result.get('diagnosis', ''),
                              'message': f'🔧 Fixed cell [{idx + 1}]: {fix_result.get("diagnosis", "")}'})

                        # Redeploy the notebook with fixed cells
                        emit({'type': 'redeploy',
                              'message': 'Redeploying notebook with fix...'})
                        self._redeploy_notebook(
                            deployer, notebook_item_id, current_cells,
                            generator, config,
                        )
                        continue
                    else:
                        emit({'type': 'cell_unfixable', 'index': idx,
                              'message': f'AI could not produce a different fix for cell [{idx + 1}]'})
                        break
            else:
                emit({'type': 'unfixable',
                      'message': 'Could not determine which cell failed.'})
                break

        # If we exit the loop, healing incomplete
        healed_count = sum(1 for i, c in enumerate(current_cells) if c['code'] != cells[i]['code'])
        return {
            'success': False,
            'cells': [{'index': i, 'title': c['title'], 'status': 'fail' if c['code'] == cells[i]['code'] else 'healed',
                        'code': c['code'], 'original_code': cells[i]['code'],
                        'healed': c['code'] != cells[i]['code']}
                       for i, c in enumerate(current_cells)],
            'summary': f'Healing incomplete after {MAX_FIX_ATTEMPTS} attempts. {healed_count} cells fixed.',
            'healed': healed_count,
        }

    def _ai_fix_from_run_error(self, cells, error_message):
        """Ask Claude to identify the failing cell from a notebook run error and fix it."""
        cells_summary = '\n\n'.join(
            f"--- Cell [{i + 1}]: {c['title']} ---\n```python\n{c['code']}\n```"
            for i, c in enumerate(cells)
        )
        prompt = (
            f"A Fabric notebook with {len(cells)} cells failed during execution.\n\n"
            f"**Error:**\n```\n{str(error_message)[:3000]}\n```\n\n"
            f"**Notebook cells:**\n{cells_summary}\n\n"
            f"Identify which cell (by index, 0-based) caused the error and provide the fix.\n"
            f"Respond with JSON: {{\"cell_index\": N, \"diagnosis\": \"...\", "
            f"\"fixed_code\": \"...\", \"changes_made\": [...]}}"
        )

        try:
            msg = self.claude.messages.create(
                model=MODEL,
                max_tokens=4096,
                system=HEAL_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            return self._parse_json(msg.content[0].text)
        except Exception as e:
            logger.error(f"AI fix from run error: {e}")
            return {'cell_index': None, 'diagnosis': str(e)}

    def _redeploy_notebook(self, deployer, notebook_item_id, cells,
                            generator, config):
        """Regenerate and update the notebook in Fabric with healed cells."""
        try:
            # Rebuild the .ipynb with updated cells
            notebook = generator.generate(
                source_path=config.get('source_path', ''),
                source_type=config.get('source_type', 'lakehouse'),
                target_schema=config.get('target_schema', 'dbo'),
                target_table=config.get('target_table', ''),
                load_mode=config.get('load_mode', 'overwrite'),
                merge_keys=config.get('merge_keys', []),
                selected_columns=config.get('selected_columns', []),
                notebook_name=config.get('notebook_name', 'json_loader'),
                multiline=config.get('multiline', True),
                is_array=config.get('is_array', False),
            )

            # Override cells with healed code
            code_cells = [c for c in notebook.get('cells', []) if c.get('cell_type') == 'code']
            for i, healed_cell in enumerate(cells):
                if i < len(code_cells):
                    code_cells[i]['source'] = [healed_cell['code']]

            # Update definition in Fabric
            nb_def = generator.generate_fabric_definition(notebook)
            deployer._update_item_definition(notebook_item_id, nb_def)
            logger.info("Notebook redeployed with healed cells")
        except Exception as e:
            logger.error(f"Redeploy error: {e}")
