import React, { useState, useEffect } from 'react';
import {
  Activity, Zap, CheckCircle2, XCircle, AlertTriangle,
  Loader2, Play, RefreshCw, Wrench, ChevronDown, ChevronUp,
  Copy, Check, Shield, Server, Plug, AlertOctagon,
  Clock, Terminal, Table2, Pencil, Save, UploadCloud,
} from 'lucide-react';
import { healNotebookStream, reviewNotebook, testFabricConnection } from '../services/api';

// ---- Pre-flight validation (catches invalid paths, empty configs BEFORE execution) ----
function runPreflightChecks(cells, config) {
  const errors = [];

  // Valid Fabric path prefixes
  const VALID_PATH_PREFIXES = ['files/', 'tables/', 'abfss://', '/lakehouse/default/', 'https://', 'wasbs://'];

  // Config-level checks
  if (!config?.source_path || config.source_path.trim() === '') {
    errors.push({ cell: 'Config', message: 'Source path is empty. The notebook will fail when reading JSON.' });
  } else {
    const sp = config.source_path.trim();
    // Check for obviously bad paths
    if (sp.includes('\\')) {
      errors.push({ cell: 'Config', message: 'Source path uses backslashes. Fabric uses forward slashes (Files/raw/data.json or abfss://).' });
    }
    if (sp.startsWith('C:') || sp.startsWith('D:') || sp.startsWith('/Users/') || sp.startsWith('c:') || sp.startsWith('d:')) {
      errors.push({ cell: 'Config', message: `Source path "${sp}" looks like a local file path. Use a Fabric Lakehouse path (Files/...) or ABFSS URL.` });
    }
    if (sp === 'source_path' || sp === '{source_path}' || sp === '<path>') {
      errors.push({ cell: 'Config', message: 'Source path is a placeholder. Enter the actual file path in your Lakehouse.' });
    }
    // Check if path matches any known valid Fabric path pattern
    const lowerSp = sp.toLowerCase();
    const hasValidPrefix = VALID_PATH_PREFIXES.some(prefix => lowerSp.startsWith(prefix));
    if (!hasValidPrefix) {
      errors.push({
        cell: 'Config',
        message: `Source path "${sp}" doesn't start with a known Fabric pattern (Files/, abfss://, /lakehouse/default/). ` +
                 `This path may not resolve on Fabric Spark. Typical Lakehouse paths start with "Files/".`
      });
    }
    // Check for suspicious path keywords
    const suspicious = ['test', 'example', 'sample', 'your_', 'todo', 'replace', 'placeholder', 'dummy', 'fake'];
    if (suspicious.some(s => lowerSp.includes(s))) {
      errors.push({ cell: 'Config', message: `Source path "${sp}" looks like a test/placeholder value. Is this the real file path?` });
    }
    // Check file extension
    if (!lowerSp.endsWith('.json') && !lowerSp.endsWith('.jsonl') && !lowerSp.endsWith('/') && !lowerSp.includes('*')) {
      errors.push({ cell: 'Config', message: `Source path "${sp}" doesn't end in .json — spark.read.json() expects a JSON file or directory.` });
    }
  }

  if (!config?.target_table || config.target_table.trim() === '') {
    errors.push({ cell: 'Config', message: 'Target table name is empty.' });
  }

  if (!config?.target_schema || config.target_schema.trim() === '') {
    errors.push({ cell: 'Config', message: 'Target schema is empty.' });
  }

  if (config?.load_mode === 'merge' && (!config?.merge_keys || config.merge_keys.length === 0)) {
    errors.push({ cell: 'Config', message: 'Merge mode selected but no merge keys defined.' });
  }

  // Cell-level checks
  if (cells && cells.length > 0) {
    for (let i = 0; i < cells.length; i++) {
      const code = cells[i]?.code || '';
      const title = cells[i]?.title || `Cell ${i + 1}`;

      // Check for empty code cells
      if (!code.trim()) {
        errors.push({ cell: `[${i + 1}] ${title}`, message: 'Cell has no code.' });
      }

      // Check for placeholder paths in code
      if (code.includes('source_path = ""') || code.includes("source_path = ''")) {
        errors.push({ cell: `[${i + 1}] ${title}`, message: 'source_path is empty string — will fail on spark.read.json().' });
      }

      // Check for T-SQL types that shouldn't be in Spark
      const tsqlTypes = code.match(/\b(NVARCHAR|DATETIME2|BIT|MONEY|UNIQUEIDENTIFIER|NCHAR)\b/gi);
      if (tsqlTypes) {
        errors.push({ cell: `[${i + 1}] ${title}`, message: `T-SQL types found: ${[...new Set(tsqlTypes)].join(', ')}. These should be Spark types.` });
      }

      // Check for square brackets around columns
      if (/\[(?!0-9)\w+\]/.test(code) && !code.includes('import')) {
        errors.push({ cell: `[${i + 1}] ${title}`, message: 'Square brackets [column] detected — Spark SQL uses `backticks`.' });
      }

      // Check for ARRAY types in CREATE TABLE DDL (Warehouse doesn't support them)
      const arrayInDDL = code.match(/`\w+`\s+(ARRAY|MAP|STRUCT)\b/gi);
      if (arrayInDDL) {
        errors.push({ cell: `[${i + 1}] ${title}`, message: `Complex types in DDL: ${[...new Set(arrayInDDL)].join(', ')}. Fabric Warehouse does NOT support ARRAY/STRUCT/MAP — use STRING.` });
      }

      // Check for missing ARRAY→STRING conversion before write
      if ((code.includes('synapsesql') || code.includes('saveAsTable')) && !code.includes('df_typed')) {
        errors.push({ cell: `[${i + 1}] ${title}`, message: 'Write cell may be using df_selected (no type conversion). Ensure ARRAY columns are converted to STRING first.' });
      }
    }
  }

  return errors;
}

const STATUS_ICON = {
  pass: <CheckCircle2 className="w-4 h-4 text-green-500" />,
  healed: <Wrench className="w-4 h-4 text-blue-500" />,
  warn: <AlertTriangle className="w-4 h-4 text-yellow-500" />,
  fail: <XCircle className="w-4 h-4 text-red-500" />,
  pending: <Loader2 className="w-4 h-4 text-gray-400 animate-spin" />,
  running: <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />,
};

const STATUS_LABEL = {
  pass: 'Passed',
  healed: 'Auto-Healed',
  warn: 'Warning',
  fail: 'Failed',
  pending: 'Pending',
  running: 'Running',
};

const STATUS_BG = {
  pass: 'bg-green-50 border-green-200',
  healed: 'bg-blue-50 border-blue-200',
  warn: 'bg-yellow-50 border-yellow-200',
  fail: 'bg-red-50 border-red-200',
  pending: 'bg-gray-50 border-gray-200',
  running: 'bg-blue-50 border-blue-200',
};

export default function NotebookHealer({ cells, config, onHealComplete }) {
  const [healing, setHealing] = useState(false);
  const [result, setResult] = useState(null);
  const [expandedCells, setExpandedCells] = useState({});
  const [copied, setCopied] = useState(null);
  const [editingCells, setEditingCells] = useState({}); // { index: editedCode }
  const [editMode, setEditMode] = useState({}); // { index: true } — which cells are in edit mode
  const [hasUnsyncedEdits, setHasUnsyncedEdits] = useState(false);
  const [mode, setMode] = useState('review'); // auto, review, livy
  const [showFabricConfig, setShowFabricConfig] = useState(false);
  const [fabricConfig, setFabricConfig] = useState({
    workspace_id: localStorage.getItem('fabric_workspace_id') || '',
    lakehouse_id: localStorage.getItem('fabric_lakehouse_id') || '',
    warehouse_id: localStorage.getItem('fabric_warehouse_id') || '',
  });
  const [preflightErrors, setPreflightErrors] = useState([]);
  const [connTest, setConnTest] = useState(null); // null | 'testing' | { token, workspace, lakehouse, livy, ... }

  // Save fabric config to localStorage
  useEffect(() => {
    if (fabricConfig.workspace_id) localStorage.setItem('fabric_workspace_id', fabricConfig.workspace_id);
    if (fabricConfig.lakehouse_id) localStorage.setItem('fabric_lakehouse_id', fabricConfig.lakehouse_id);
    if (fabricConfig.warehouse_id) localStorage.setItem('fabric_warehouse_id', fabricConfig.warehouse_id);
  }, [fabricConfig]);

  // Pre-flight validation whenever cells or config change
  useEffect(() => {
    const errors = runPreflightChecks(cells, config);
    setPreflightErrors(errors);
  }, [cells, config]);

  // Reset connection test when IDs change
  useEffect(() => {
    setConnTest(null);
  }, [fabricConfig.workspace_id, fabricConfig.lakehouse_id]);

  const doTestConnection = async () => {
    if (!fabricConfig.workspace_id) return;
    setConnTest('testing');
    try {
      const res = await testFabricConnection(fabricConfig.workspace_id, fabricConfig.lakehouse_id);
      setConnTest(res);
    } catch (err) {
      setConnTest({ token: false, workspace: false, lakehouse: false, livy: false, errors: [err.message] });
    }
  };

  const startHealing = async (selectedMode) => {
    if (!cells || cells.length === 0) return;

    const healMode = selectedMode || mode;

    // If executing on Fabric, require workspace + lakehouse IDs
    if (healMode !== 'review' && (!fabricConfig.workspace_id || !fabricConfig.lakehouse_id)) {
      setShowFabricConfig(true);
      setResult({
        success: false,
        summary: 'Please provide Fabric Workspace ID and Lakehouse ID to execute on Fabric.',
        cells: [],
      });
      return;
    }

    setHealing(true);
    setResult(null);
    setExpandedCells({});
    setEditingCells({});
    setEditMode({});
    setHasUnsyncedEdits(false);

    const ctx = {
      target_schema: config?.target_schema,
      target_table: config?.target_table,
      load_mode: config?.load_mode,
      selected_columns: config?.selected_columns,
      source_path: config?.source_path,
    };

    const apiKey = localStorage.getItem('anthropic_api_key') || '';

    // Initialize a streaming result with placeholder cells
    const streamResult = {
      success: false,
      cells: cells.map((c, i) => ({
        index: i,
        title: c.title || `Cell ${i + 1}`,
        status: 'pending',
        code: c.code || '',
        original_code: c.code || '',
        healed: false,
        issues: [],
        error_history: [],
        output: '',
        execution_time_s: 0,
      })),
      summary: 'Starting...',
      mode: healMode,
      total_time_s: 0,
    };

    // Show all cells immediately (pending state)
    setResult({ ...streamResult });
    // Expand all by default
    const allExpanded = {};
    cells.forEach((_, idx) => { allExpanded[idx] = true; });
    setExpandedCells(allExpanded);

    try {
      // Track which cell is currently running for the spinner
      let runningIndex = -1;

      await healNotebookStream(cells, ctx, {
        apiKey,
        workspaceId: fabricConfig.workspace_id,
        lakehouseId: fabricConfig.lakehouse_id,
        warehouseId: fabricConfig.warehouse_id,
        mode: healMode,
      }, (event) => {
        const type = event.type;

        if (type === 'cell_start') {
          // Mark cell as running
          runningIndex = event.index;
          streamResult.cells[event.index] = {
            ...streamResult.cells[event.index],
            status: 'running',
          };
          streamResult.summary = `Executing cell [${event.index + 1}/${cells.length}]: ${event.title || ''}`;
          setResult({ ...streamResult, cells: [...streamResult.cells] });
        }

        if (type === 'cell_complete') {
          // Replace placeholder with real result
          const idx = event.index;
          streamResult.cells[idx] = {
            index: idx,
            title: event.title || streamResult.cells[idx].title,
            status: event.status || 'pass',
            code: event.code || streamResult.cells[idx].code,
            original_code: event.original_code || streamResult.cells[idx].original_code,
            healed: event.healed || false,
            attempts: event.attempts || 1,
            issues: event.issues || [],
            error_history: event.error_history || [],
            output: event.output || '',
            execution_time_s: event.execution_time_s || 0,
            summary: event.summary || '',
            review_summary: event.review_summary || '',
          };
          setResult({ ...streamResult, cells: [...streamResult.cells] });
        }

        if (type === 'done' || type === 'complete') {
          streamResult.success = event.success;
          streamResult.summary = event.summary || '';
          streamResult.total_time_s = event.total_time_s || 0;
          streamResult.passed = event.passed || 0;
          streamResult.failed = event.failed || 0;
          streamResult.healed = event.healed || 0;
          streamResult.mode = event.mode || healMode;
          setResult({ ...streamResult, cells: [...streamResult.cells] });
        }

        if (type === 'error') {
          streamResult.success = false;
          streamResult.summary = `Error: ${event.message}`;
          setResult({ ...streamResult, cells: [...streamResult.cells] });
        }
      });

      // Final state update
      setResult({ ...streamResult, cells: [...streamResult.cells] });

      // Notify parent with healed cells
      if (onHealComplete && streamResult.cells) {
        const healedCells = streamResult.cells.map((c, i) => ({
          title: c.title || cells[i]?.title,
          code: c.code || cells[i]?.code,
          healed: c.healed,
        }));
        onHealComplete(healedCells, streamResult);
        setHasUnsyncedEdits(false);
      }
    } catch (err) {
      setResult({
        success: false,
        summary: `Error: ${err.message || err}`,
        cells: streamResult.cells,
      });
    } finally {
      setHealing(false);
    }
  };

  // Start editing a cell
  const startEditCell = (index, currentCode) => {
    setEditMode(prev => ({ ...prev, [index]: true }));
    if (!(index in editingCells)) {
      setEditingCells(prev => ({ ...prev, [index]: currentCode }));
    }
  };

  // Save cell edit (locally — apply to result state)
  const saveEditCell = (index) => {
    if (result && result.cells && index in editingCells) {
      const updatedCells = [...result.cells];
      updatedCells[index] = {
        ...updatedCells[index],
        code: editingCells[index],
        healed: editingCells[index] !== updatedCells[index].original_code,
      };
      setResult({ ...result, cells: updatedCells });
      setHasUnsyncedEdits(true);
    }
    setEditMode(prev => ({ ...prev, [index]: false }));
  };

  // Cancel cell edit
  const cancelEditCell = (index) => {
    setEditMode(prev => ({ ...prev, [index]: false }));
    // Reset to current result code
    if (result?.cells?.[index]) {
      setEditingCells(prev => ({ ...prev, [index]: result.cells[index].code }));
    }
  };

  // Apply all edits to the left preview panel
  const applyEditsToPreview = () => {
    if (onHealComplete && result?.cells) {
      const updatedCells = result.cells.map((c, i) => ({
        title: c.title || cells[i]?.title,
        code: c.code,
        healed: c.healed,
      }));
      onHealComplete(updatedCells, result);
      setHasUnsyncedEdits(false);
    }
  };

  const toggleCell = (index) => {
    setExpandedCells(prev => ({ ...prev, [index]: !prev[index] }));
  };

  const copyCode = (code, index) => {
    navigator.clipboard.writeText(code);
    setCopied(index);
    setTimeout(() => setCopied(null), 2000);
  };

  const overallBg = result
    ? result.success
      ? 'from-green-50 to-emerald-50'
      : 'from-red-50 to-orange-50'
    : 'from-slate-50 to-blue-50';

  return (
    <div className={`bg-gradient-to-br ${overallBg} rounded-xl shadow-sm border border-gray-200 overflow-hidden`}>
      {/* Header */}
      <div className="p-4 border-b border-gray-200 bg-white/80 backdrop-blur">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-gradient-to-br from-purple-500 to-blue-600 rounded-lg flex items-center justify-center">
              <Shield className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-gray-900">
                AI Self-Healing
              </h2>
              <p className="text-xs text-gray-500">
                {result
                  ? result.summary || 'Review complete'
                  : `${cells?.length || 0} cells ready for review`}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Fabric config toggle */}
            <button
              onClick={() => setShowFabricConfig(v => !v)}
              className={`p-1.5 rounded-md border transition ${
                showFabricConfig ? 'bg-blue-50 border-blue-300 text-blue-600' : 'border-gray-300 text-gray-400 hover:text-gray-600'
              }`}
              title="Fabric Connection Settings"
            >
              <Server className="w-4 h-4" />
            </button>

            {/* Mode selector */}
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              disabled={healing}
              className="text-xs border border-gray-300 rounded-md px-2 py-1.5 bg-white"
            >
              <option value="review">AI Review Only</option>
              <option value="auto">Auto (Fabric → AI Fallback)</option>
              <option value="livy">Execute on Fabric (Livy)</option>
            </select>

            {/* Heal button */}
            <button
              onClick={() => startHealing()}
              disabled={healing || !cells?.length}
              className={`flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm
                ${healing
                  ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                  : 'bg-gradient-to-r from-purple-600 to-blue-600 text-white hover:from-purple-700 hover:to-blue-700'
                }`}
            >
              {healing ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  {mode === 'review' ? 'Reviewing...' : 'Executing & Healing...'}
                </>
              ) : result ? (
                <>
                  <RefreshCw className="w-4 h-4" />
                  Re-Heal
                </>
              ) : (
                <>
                  {mode === 'review' ? <Shield className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                  {mode === 'review' ? 'AI Review' : 'Execute & Heal'}
                </>
              )}
            </button>
          </div>
        </div>

        {/* Fabric Connection Config Panel */}
        {showFabricConfig && (
          <div className="px-4 py-3 bg-blue-50/50 border-b border-blue-200">
            <div className="flex items-center gap-2 mb-2">
              <Plug className="w-4 h-4 text-blue-600" />
              <span className="text-sm font-medium text-blue-800">Fabric Connection</span>
              <span className="text-[10px] text-blue-500">(required for Execute & Heal mode)</span>
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Workspace ID</label>
                <input
                  type="text"
                  value={fabricConfig.workspace_id}
                  onChange={(e) => setFabricConfig(f => ({ ...f, workspace_id: e.target.value }))}
                  placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                  className="w-full border border-gray-300 rounded-md px-2 py-1.5 text-xs font-mono focus:ring-2 focus:ring-blue-400 focus:border-blue-400"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Lakehouse ID</label>
                <input
                  type="text"
                  value={fabricConfig.lakehouse_id}
                  onChange={(e) => setFabricConfig(f => ({ ...f, lakehouse_id: e.target.value }))}
                  placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                  className="w-full border border-gray-300 rounded-md px-2 py-1.5 text-xs font-mono focus:ring-2 focus:ring-blue-400 focus:border-blue-400"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Warehouse ID</label>
                <input
                  type="text"
                  value={fabricConfig.warehouse_id}
                  onChange={(e) => setFabricConfig(f => ({ ...f, warehouse_id: e.target.value }))}
                  placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                  className="w-full border border-gray-300 rounded-md px-2 py-1.5 text-xs font-mono focus:ring-2 focus:ring-blue-400 focus:border-blue-400"
                />
              </div>
            </div>
            <div className="flex items-center gap-2 mt-2">
              <button
                onClick={doTestConnection}
                disabled={connTest === 'testing' || !fabricConfig.workspace_id}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition
                  ${connTest === 'testing'
                    ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                    : 'bg-blue-600 text-white hover:bg-blue-700'}`}
              >
                {connTest === 'testing' ? (
                  <><Loader2 className="w-3 h-3 animate-spin" /> Testing...</>
                ) : (
                  <><Plug className="w-3 h-3" /> Test Connection</>
                )}
              </button>

              {/* Connection test results */}
              {connTest && connTest !== 'testing' && (
                <div className="flex items-center gap-3 text-xs">
                  <span className={connTest.token ? 'text-green-600' : 'text-red-500'}>
                    {connTest.token ? <CheckCircle2 className="w-3.5 h-3.5 inline mr-0.5" /> : <XCircle className="w-3.5 h-3.5 inline mr-0.5" />}
                    Token
                  </span>
                  <span className={connTest.workspace ? 'text-green-600' : 'text-red-500'}>
                    {connTest.workspace ? <CheckCircle2 className="w-3.5 h-3.5 inline mr-0.5" /> : <XCircle className="w-3.5 h-3.5 inline mr-0.5" />}
                    Workspace{connTest.workspace_name ? `: ${connTest.workspace_name}` : ''}
                  </span>
                  <span className={connTest.lakehouse ? 'text-green-600' : 'text-red-500'}>
                    {connTest.lakehouse ? <CheckCircle2 className="w-3.5 h-3.5 inline mr-0.5" /> : <XCircle className="w-3.5 h-3.5 inline mr-0.5" />}
                    Lakehouse{connTest.lakehouse_name ? `: ${connTest.lakehouse_name}` : ''}
                  </span>
                  <span className={connTest.livy ? 'text-green-600' : 'text-red-500'}>
                    {connTest.livy ? <CheckCircle2 className="w-3.5 h-3.5 inline mr-0.5" /> : <XCircle className="w-3.5 h-3.5 inline mr-0.5" />}
                    Livy
                  </span>
                </div>
              )}
            </div>

            {/* Error messages from connection test */}
            {connTest && connTest !== 'testing' && connTest.errors && connTest.errors.length > 0 && (
              <div className="mt-1.5 text-[10px] text-red-600 bg-red-50 rounded px-2 py-1">
                {connTest.errors.map((e, i) => <div key={i}>⚠ {e}</div>)}
              </div>
            )}

            <p className="text-[10px] text-gray-500 mt-1.5">
              Azure CLI must be logged in (<code className="bg-gray-100 px-1 rounded">az login</code>).
              Find IDs in Fabric portal URL: <code className="bg-gray-100 px-1 rounded">app.fabric.microsoft.com/groups/WORKSPACE_ID/...</code>
              Lakehouse: <code className="bg-gray-100 px-1 rounded">.../lakehouses/LAKEHOUSE_ID</code> | Warehouse: <code className="bg-gray-100 px-1 rounded">.../datawarehouses/WAREHOUSE_ID</code>
            </p>
          </div>
        )}

        {/* Pre-flight validation warnings */}
        {preflightErrors.length > 0 && !result && (
          <div className="px-4 py-2 bg-amber-50 border-b border-amber-200">
            <div className="flex items-center gap-1.5 mb-1">
              <AlertOctagon className="w-3.5 h-3.5 text-amber-600" />
              <span className="text-xs font-semibold text-amber-700">Pre-flight Issues Detected</span>
            </div>
            <ul className="space-y-0.5">
              {preflightErrors.map((err, i) => (
                <li key={i} className="text-[11px] text-amber-700 flex items-start gap-1.5">
                  <span className="text-amber-400 mt-0.5">•</span>
                  <span><strong>{err.cell || 'Config'}:</strong> {err.message}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Progress bar when healing */}
        {healing && (
          <div className="px-4 pb-3 pt-2">
            <div className="w-full bg-gray-200 rounded-full h-1.5 overflow-hidden">
              <div className="h-full bg-gradient-to-r from-purple-500 to-blue-500 rounded-full transition-all duration-500"
                   style={{ width: result?.cells ? `${Math.max(5, (result.cells.filter(c => c.status !== 'pending' && c.status !== 'running').length / result.cells.length) * 100)}%` : '5%' }} />
            </div>
            <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
              <Activity className="w-3 h-3 animate-pulse" />
              {result?.summary || (mode === 'review'
                ? 'AI is reviewing each cell for issues...'
                : 'Executing cells on Fabric Spark and auto-healing errors...')}
            </p>
          </div>
        )}
      </div>

      {/* Results */}
      {result && result.cells && (
        <div className="p-4 space-y-3 max-h-[500px] overflow-auto">
          {/* Apply edits to notebook button */}
          {!healing && (
            <div className="flex items-center justify-between px-3 py-2 rounded-lg bg-white/80 border border-gray-200">
              <span className="text-xs text-gray-500">
                {hasUnsyncedEdits
                  ? <span className="text-amber-600 font-medium flex items-center gap-1"><Pencil className="w-3 h-3" /> You have unsaved edits — click Apply to update the notebook</span>
                  : <span className="flex items-center gap-1"><CheckCircle2 className="w-3 h-3 text-green-500" /> Notebook preview is up to date</span>}
              </span>
              <button
                onClick={applyEditsToPreview}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition shadow-sm ${
                  hasUnsyncedEdits
                    ? 'bg-gradient-to-r from-amber-500 to-orange-500 text-white hover:from-amber-600 hover:to-orange-600 animate-pulse'
                    : 'bg-blue-600 text-white hover:bg-blue-700'
                }`}
              >
                <UploadCloud className="w-3.5 h-3.5" />
                Apply to Notebook
              </button>
            </div>
          )}

          {/* Summary banner */}
          {result.total_time_s > 0 && (
            <div className="flex items-center gap-3 px-3 py-2 rounded-lg bg-white/80 border border-gray-200 text-xs">
              <div className="flex items-center gap-1.5 text-gray-600">
                <Clock className="w-3.5 h-3.5" />
                <span className="font-semibold">{result.total_time_s}s</span>
                <span className="text-gray-400">total</span>
              </div>
              <span className="text-gray-300">|</span>
              <span className="text-gray-500">
                Mode: <span className="font-medium text-gray-700">{result.mode === 'livy' ? 'Fabric Livy' : result.mode === 'review_only' ? 'AI Review' : result.mode}</span>
              </span>
            </div>
          )}

          {/* Summary stats */}
          <div className="grid grid-cols-4 gap-2 text-center">
            <Stat label="Total" value={result.cells.length} color="gray" />
            <Stat
              label="Passed"
              value={result.cells.filter(c => c.status === 'pass').length}
              color="green"
            />
            <Stat
              label="Healed"
              value={result.cells.filter(c => c.healed).length}
              color="blue"
            />
            <Stat
              label="Failed"
              value={result.cells.filter(c => c.status === 'fail' || c.status === 'warn').length}
              color="red"
            />
          </div>

          {/* Per-cell results */}
          {result.cells.map((cell, i) => (
            <div
              key={i}
              className={`rounded-lg border ${STATUS_BG[cell.status] || STATUS_BG.pending} overflow-hidden`}
            >
              {/* Cell header */}
              <button
                onClick={() => toggleCell(i)}
                className="w-full px-3 py-2 flex items-center justify-between text-left hover:bg-white/50 transition"
              >
                <div className="flex items-center gap-2">
                  {STATUS_ICON[cell.status] || STATUS_ICON.pending}
                  <span className="text-sm font-medium text-gray-800">
                    [{i + 1}] {cell.title}
                  </span>
                  {cell.healed && (
                    <span className="text-[10px] px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded-full font-medium">
                      AUTO-FIXED
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {cell.execution_time_s > 0 && (
                    <span className="text-[10px] text-gray-400 flex items-center gap-0.5 font-mono">
                      <Clock className="w-3 h-3" />
                      {cell.execution_time_s}s
                    </span>
                  )}
                  <span className={`text-xs font-medium ${
                    cell.status === 'pass' ? 'text-green-600' :
                    cell.status === 'healed' ? 'text-blue-600' :
                    cell.status === 'warn' ? 'text-yellow-600' :
                    'text-red-600'
                  }`}>
                    {STATUS_LABEL[cell.status] || cell.status}
                  </span>
                  {expandedCells[i]
                    ? <ChevronUp className="w-4 h-4 text-gray-400" />
                    : <ChevronDown className="w-4 h-4 text-gray-400" />}
                </div>
              </button>

              {/* Expanded cell detail */}
              {expandedCells[i] && (
                <div className="px-3 pb-3 space-y-2 border-t border-gray-200/50">
                  {/* AI Review Result Card */}
                  {(cell.issues?.length > 0 || cell.summary || cell.review_summary) && (
                    <div className="mt-2 rounded-lg border border-gray-200 bg-white overflow-hidden">
                      <div className={`px-3 py-1.5 text-xs font-semibold flex items-center gap-1.5 ${
                        cell.status === 'pass' ? 'bg-green-50 text-green-700 border-b border-green-100' :
                        cell.status === 'warn' ? 'bg-amber-50 text-amber-700 border-b border-amber-100' :
                        cell.status === 'fail' ? 'bg-red-50 text-red-700 border-b border-red-100' :
                        'bg-blue-50 text-blue-700 border-b border-blue-100'
                      }`}>
                        {cell.status === 'pass' ? <CheckCircle2 className="w-3.5 h-3.5" /> :
                         cell.status === 'fail' ? <XCircle className="w-3.5 h-3.5" /> :
                         <AlertTriangle className="w-3.5 h-3.5" />}
                        AI Review Result
                      </div>
                      <div className="p-3 space-y-2">
                        {/* Issues list */}
                        {cell.issues?.length > 0 && (
                          <div className="space-y-1.5">
                            {cell.issues.map((issue, j) => (
                              <div key={j} className={`flex items-start gap-2 text-xs rounded-md px-2.5 py-1.5 ${
                                issue.severity === 'error' ? 'bg-red-50 text-red-700' :
                                issue.severity === 'warning' ? 'bg-amber-50 text-amber-700' :
                                'bg-blue-50 text-blue-600'
                              }`}>
                                {issue.severity === 'error' ? (
                                  <XCircle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                                ) : issue.severity === 'warning' ? (
                                  <AlertTriangle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                                ) : (
                                  <CheckCircle2 className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                                )}
                                <span>{issue.message}</span>
                              </div>
                            ))}
                          </div>
                        )}
                        {cell.issues?.length === 0 && cell.status === 'pass' && (
                          <div className="flex items-center gap-2 text-xs text-green-600 bg-green-50 rounded-md px-2.5 py-1.5">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            No issues found — cell looks good
                          </div>
                        )}
                        {/* Review summary */}
                        {(cell.summary || cell.review_summary) && (
                          <p className="text-[11px] text-gray-600 italic border-t border-gray-100 pt-2 mt-1">
                            {cell.review_summary || cell.summary}
                          </p>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Cell code — editable after healing */}
                  {cell.code && (
                    <div className="mt-2">
                      <div className="flex items-center justify-between mb-1">
                        <span className={`text-xs font-medium flex items-center gap-1 ${cell.healed ? 'text-blue-700' : 'text-gray-600'}`}>
                          {cell.healed ? <Wrench className="w-3 h-3" /> : <Terminal className="w-3 h-3" />}
                          {cell.healed ? 'Fixed Code' : 'Code'}
                          {editMode[i] && <span className="text-[10px] text-amber-500 ml-1">(editing)</span>}
                        </span>
                        <div className="flex items-center gap-1.5">
                          {!healing && !editMode[i] && (
                            <button
                              onClick={() => startEditCell(i, cell.code)}
                              className="flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-gray-100 hover:bg-amber-100 text-gray-500 hover:text-amber-700 transition"
                              title="Edit this cell"
                            >
                              <Pencil className="w-3 h-3" /> Edit
                            </button>
                          )}
                          {editMode[i] && (
                            <>
                              <button
                                onClick={() => saveEditCell(i)}
                                className="flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-green-100 hover:bg-green-200 text-green-700 transition"
                                title="Save changes"
                              >
                                <Save className="w-3 h-3" /> Save
                              </button>
                              <button
                                onClick={() => cancelEditCell(i)}
                                className="flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-gray-100 hover:bg-gray-200 text-gray-500 transition"
                                title="Cancel edit"
                              >
                                <XCircle className="w-3 h-3" /> Cancel
                              </button>
                            </>
                          )}
                          <button
                            onClick={() => copyCode(editMode[i] ? (editingCells[i] ?? cell.code) : cell.code, `fixed-${i}`)}
                            className="text-gray-400 hover:text-gray-600"
                          >
                            {copied === `fixed-${i}`
                              ? <Check className="w-3.5 h-3.5 text-green-500" />
                              : <Copy className="w-3.5 h-3.5" />}
                          </button>
                        </div>
                      </div>
                      {editMode[i] ? (
                        <textarea
                          value={editingCells[i] ?? cell.code}
                          onChange={(e) => setEditingCells(prev => ({ ...prev, [i]: e.target.value }))}
                          className="w-full text-[11px] font-mono bg-white rounded-md p-2 border border-amber-300 focus:ring-2 focus:ring-amber-400 focus:border-amber-400 resize-y"
                          style={{ minHeight: '120px', maxHeight: '400px' }}
                          spellCheck={false}
                        />
                      ) : (
                        <pre className={`text-[11px] bg-white/80 rounded-md p-2 overflow-x-auto max-h-[200px] border ${cell.healed ? 'border-blue-200' : 'border-gray-200'}`}>
                          <code>{cell.code}</code>
                        </pre>
                      )}
                    </div>
                  )}

                  {/* Execution / Review output */}
                  {cell.output && cell.output.trim() && (
                    <CellOutput output={cell.output} status={cell.status} isReview={cell.execution_time_s === 0} />
                  )}

                  {/* Error history (from Livy execution) */}
                  {cell.error_history && cell.error_history.length > 0 && (
                    <div className="mt-2 space-y-1">
                      <span className="text-xs font-medium text-red-700">Error History:</span>
                      {cell.error_history.map((eh, k) => (
                        <pre key={k} className="text-[10px] bg-red-50 text-red-700 rounded p-1.5 overflow-x-auto max-h-[100px]">
                          Attempt {eh.attempt}: {eh.error}
                        </pre>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}

          {/* Events timeline (collapsed by default) */}
          {result.events && result.events.length > 0 && (
            <EventTimeline events={result.events} />
          )}
        </div>
      )}

      {/* Empty state */}
      {!result && !healing && (
        <div className="p-8 text-center text-gray-400">
          <Shield className="w-10 h-10 mx-auto mb-3 text-gray-300" />
          <p className="text-sm font-medium text-gray-500">Self-Healing Ready</p>
          <p className="text-xs mt-1 max-w-md mx-auto">
            {mode === 'review' ? (
              <>
                <strong>AI Review</strong> — Scans each cell for syntax, type, and compatibility issues using Claude AI.
              </>
            ) : (
              <>
                <strong>Execute & Heal</strong> — Runs each cell on Fabric Spark via Livy, catches <em>real</em> runtime errors
                (invalid paths, missing tables, schema mismatches), and AI auto-fixes them.
                <br />
                <span className="text-amber-500 mt-1 inline-block">
                  Requires Fabric Workspace ID + Lakehouse ID + <code className="bg-gray-100 px-1 rounded">az login</code>
                </span>
              </>
            )}
          </p>
        </div>
      )}
    </div>
  );
}

/**
 * Parse Spark df.show() text table output into structured rows/cols.
 * Detects +---+---+  |col1|col2|  patterns.
 */
function parseSparkTable(text) {
  const lines = text.split('\n');
  const tables = [];
  let i = 0;

  while (i < lines.length) {
    // Look for separator line: +----+----+
    if (/^\+[-+]+\+$/.test(lines[i].trim())) {
      const sepLine = lines[i].trim();
      const headerIdx = i + 1;
      const sep2Idx = i + 2;
      // Need header row and second separator
      if (headerIdx < lines.length && sep2Idx < lines.length &&
          lines[headerIdx].trim().startsWith('|') &&
          /^\+[-+]+\+$/.test(lines[sep2Idx].trim())) {
        // Parse header
        const headers = lines[headerIdx].split('|').filter(s => s.length > 0).map(s => s.trim());
        const rows = [];
        let j = sep2Idx + 1;
        while (j < lines.length && lines[j].trim().startsWith('|')) {
          const row = lines[j].split('|').filter(s => s.length > 0).map(s => s.trim());
          rows.push(row);
          j++;
        }
        if (headers.length > 0) {
          tables.push({ startLine: i, endLine: j, headers, rows });
        }
        i = j + 1;
        continue;
      }
    }
    i++;
  }
  return tables;
}

function CellOutput({ output, status, isReview = false }) {
  const [expanded, setExpanded] = useState(false);
  const isError = status === 'fail';
  const lines = output.split('\n');
  const isLong = lines.length > 12;

  // Try to detect and parse Spark table output
  const tables = !isError ? parseSparkTable(output) : [];
  const hasTable = tables.length > 0;

  // Extract non-table text lines (print statements, messages)
  const getTextSegments = () => {
    if (!hasTable) return [{ type: 'text', content: output }];
    const segments = [];
    let lastEnd = 0;
    for (const t of tables) {
      const before = lines.slice(lastEnd, t.startLine).join('\n').trim();
      if (before) segments.push({ type: 'text', content: before });
      segments.push({ type: 'table', ...t });
      lastEnd = t.endLine + 1;
    }
    const after = lines.slice(lastEnd).join('\n').trim();
    if (after) segments.push({ type: 'text', content: after });
    return segments;
  };

  const segments = getTextSegments();

  const outputLabel = isReview ? 'AI Review Output' : 'Execution Output';
  const labelColor = isError ? 'text-red-600' : isReview ? 'text-indigo-700' : 'text-emerald-700';
  const labelIcon = isReview ? <Shield className="w-3 h-3" /> : <Terminal className="w-3 h-3" />;

  return (
    <div className="mt-2">
      <div className="flex items-center justify-between mb-1">
        <span className={`text-xs font-medium flex items-center gap-1 ${labelColor}`}>
          {labelIcon} {outputLabel}
        </span>
        {isLong && (
          <button
            onClick={() => setExpanded(v => !v)}
            className="text-[10px] text-blue-500 hover:text-blue-700"
          >
            {expanded ? 'Show less' : `Show all (${lines.length} lines)`}
          </button>
        )}
      </div>

      {/* Error output — terminal style */}
      {isError && (
        <pre
          className="text-[11px] font-mono rounded-md p-2.5 overflow-x-auto border bg-red-950 text-red-300 border-red-800"
          style={{ maxHeight: expanded ? '400px' : '180px', overflowY: 'auto' }}
        >
          <code>{expanded ? output : lines.slice(0, 12).join('\n') + (isLong ? '\n...' : '')}</code>
        </pre>
      )}

      {/* Success output — rich rendering */}
      {!isError && (
        <div
          className="rounded-md border border-gray-200 bg-white overflow-hidden"
          style={{ maxHeight: expanded ? '500px' : '280px', overflowY: 'auto' }}
        >
          {segments.map((seg, idx) => {
            if (seg.type === 'table') {
              return (
                <div key={idx} className="overflow-x-auto">
                  <table className="w-full text-[11px] border-collapse">
                    <thead>
                      <tr className="bg-gradient-to-r from-slate-100 to-slate-50">
                        {seg.headers.map((h, hi) => (
                          <th key={hi} className="px-2.5 py-1.5 text-left font-semibold text-gray-700 border-b border-gray-200 whitespace-nowrap">
                            {h}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {seg.rows.map((row, ri) => (
                        <tr key={ri} className={ri % 2 === 0 ? 'bg-white' : 'bg-gray-50/50'}>
                          {row.map((val, vi) => (
                            <td key={vi} className="px-2.5 py-1 text-gray-600 border-b border-gray-100 font-mono whitespace-nowrap">
                              {val === 'null' ? <span className="text-gray-300 italic">null</span> : val}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {seg.rows.length > 0 && (
                    <div className="px-2.5 py-1 bg-gray-50 text-[10px] text-gray-400 border-t border-gray-100">
                      {seg.rows.length} row{seg.rows.length !== 1 ? 's' : ''}
                    </div>
                  )}
                </div>
              );
            }
            // Text segment (print output, messages)
            return (
              <div key={idx} className="px-2.5 py-2 text-[11px] font-mono text-gray-700 bg-gray-50/30 whitespace-pre-wrap border-b border-gray-100 last:border-b-0">
                {seg.content.split('\n').map((line, li) => {
                  // Highlight success/info markers
                  if (/^[✅✓]/.test(line)) return <div key={li} className="text-green-600">{line}</div>;
                  if (/^[⚠️⚠]/.test(line)) return <div key={li} className="text-amber-600">{line}</div>;
                  if (/^[❌✗]/.test(line)) return <div key={li} className="text-red-600">{line}</div>;
                  if (/^[ℹ️]/.test(line)) return <div key={li} className="text-blue-600">{line}</div>;
                  if (/^={3,}/.test(line)) return <div key={li} className="text-gray-400 font-bold">{line}</div>;
                  return <div key={li}>{line}</div>;
                })}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, color }) {
  const colors = {
    gray: 'text-gray-600 bg-gray-100',
    green: 'text-green-700 bg-green-100',
    blue: 'text-blue-700 bg-blue-100',
    red: 'text-red-700 bg-red-100',
  };
  return (
    <div className={`rounded-lg px-2 py-1.5 ${colors[color]}`}>
      <div className="text-lg font-bold">{value}</div>
      <div className="text-[10px] font-medium uppercase">{label}</div>
    </div>
  );
}

function EventTimeline({ events }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="mt-2">
      <button
        onClick={() => setExpanded(!expanded)}
        className="text-xs text-gray-500 hover:text-gray-700 flex items-center gap-1"
      >
        <Activity className="w-3 h-3" />
        {expanded ? 'Hide' : 'Show'} execution timeline ({events.length} events)
        {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
      </button>
      {expanded && (
        <div className="mt-2 space-y-1 max-h-[200px] overflow-auto">
          {events.map((ev, i) => (
            <div key={i} className="flex items-start gap-2 text-[11px] text-gray-600">
              <span className="text-gray-400 shrink-0 w-4 text-right">{i + 1}.</span>
              <span>{ev.message || ev.type}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
