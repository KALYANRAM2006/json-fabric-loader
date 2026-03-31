import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

// ---- JSON Parsing ----

export async function parseJson(jsonString) {
  const { data } = await api.post('/parse-json', { json_string: jsonString });
  return data;
}

export async function parseJsonFile(file) {
  const formData = new FormData();
  formData.append('file', file);
  const { data } = await api.post('/parse-json-file', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function scanLakehouseDirectory(config) {
  const { data } = await api.post('/scan-lakehouse-directory', config, {
    timeout: 120000, // 2 min for scanning multiple files
  });
  return data;
}

export async function listLakehouses(workspaceId) {
  const { data } = await api.post('/list-lakehouses', { workspace_id: workspaceId });
  return data;
}

export async function listLakehouseFolders(workspaceId, lakehouseName, path = 'Files') {
  const { data } = await api.post('/list-lakehouse-folders', {
    workspace_id: workspaceId,
    lakehouse_name: lakehouseName,
    path
  });
  return data;
}

export async function aiScanLakehouse(config) {
  const { data } = await api.post('/ai-scan-lakehouse', config, {
    timeout: 300000, // 5 min for AI analysis (file scanning + Claude API can be slow)
  });
  return data;
}

// ---- Notebook Generation ----

export async function generateNotebook(config) {
  const { data } = await api.post('/generate-notebook', config);
  return data;
}

export async function downloadNotebook(config) {
  const response = await api.post('/download-notebook', config, {
    responseType: 'blob',
  });
  // Trigger file download
  const url = window.URL.createObjectURL(response.data);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${config.notebook_name || 'json_loader'}.ipynb`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function previewCode(config) {
  const { data } = await api.post('/preview-code', config);
  return data;
}

// ---- Pipeline Generation ----

export async function generatePipeline(config) {
  const { data } = await api.post('/generate-pipeline', config);
  return data;
}

// ---- Fabric Deployment ----

export async function listWorkspaces() {
  const { data } = await api.get('/fabric/workspaces');
  return data;
}

export async function testFabricDeploy(workspaceId) {
  const { data } = await api.post('/fabric/test', { workspace_id: workspaceId });
  return data;
}

export async function listFabricItems(workspaceId, type) {
  const { data } = await api.post('/fabric/items', { workspace_id: workspaceId, type });
  return data;
}

export async function deployToFabric(config) {
  const { data } = await api.post('/fabric/deploy', config);
  return data;
}

// ---- AI Chat ----

export async function testClaude(apiKey) {
  const { data } = await api.post('/ai/test', { api_key: apiKey });
  return data;
}

export async function aiChat(messages, context, apiKey, cells = null) {
  const { data } = await api.post('/ai/chat', {
    messages,
    context,
    api_key: apiKey,
    cells,
  }, { timeout: 120000 }); // 2 min for longer code-editing responses
  return data;
}

export async function aiSuggestColumns(schemaSummary, useCase, apiKey) {
  const { data } = await api.post('/ai/suggest-columns', {
    schema_summary: schemaSummary,
    use_case: useCase,
    api_key: apiKey,
  });
  return data;
}

export async function aiExplainCell(code, title, apiKey) {
  const { data } = await api.post('/ai/explain-cell', {
    code,
    title,
    api_key: apiKey,
  });
  return data;
}

// ---- Self-Healing Notebook ----

export async function healNotebook(cells, context, options = {}) {
  const { data } = await api.post('/ai/heal-notebook', {
    cells,
    context,
    api_key: options.apiKey,
    workspace_id: options.workspaceId,
    lakehouse_id: options.lakehouseId,
    warehouse_id: options.warehouseId,
    mode: options.mode || 'auto',
  }, { timeout: 600000 }); // 10 min timeout — Livy cold start can take 3-5 min
  return data;
}

/**
 * Streaming version of healNotebook using SSE.
 * Calls onEvent(event) for each server event so the UI can update incrementally.
 * Key event types: init, cell_start, cell_complete, done, error
 */
export async function healNotebookStream(cells, context, options = {}, onEvent) {
  const body = JSON.stringify({
    cells,
    context,
    api_key: options.apiKey,
    workspace_id: options.workspaceId,
    lakehouse_id: options.lakehouseId,
    warehouse_id: options.warehouseId,
    mode: options.mode || 'auto',
  });

  const response = await fetch('/api/ai/heal-notebook-stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body,
  });

  if (!response.ok) {
    const err = await response.text();
    throw new Error(err || `HTTP ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    // Parse SSE lines (each event is "data: {...}\n\n")
    const lines = buffer.split('\n');
    buffer = lines.pop() || ''; // keep incomplete last line

    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed.startsWith('data: ')) {
        try {
          const event = JSON.parse(trimmed.slice(6));
          if (onEvent) onEvent(event);
        } catch {
          // ignore parse errors
        }
      }
    }
  }

  // Process any remaining buffer
  if (buffer.trim().startsWith('data: ')) {
    try {
      const event = JSON.parse(buffer.trim().slice(6));
      if (onEvent) onEvent(event);
    } catch {
      // ignore
    }
  }
}

export async function reviewNotebook(cells, context, apiKey) {
  const { data } = await api.post('/ai/review-notebook', {
    cells,
    context,
    api_key: apiKey,
  }, { timeout: 180000 }); // 3 min timeout
  return data;
}

export async function testFabricConnection(workspaceId, lakehouseId) {
  const { data } = await api.post('/ai/test-fabric-connection', {
    workspace_id: workspaceId,
    lakehouse_id: lakehouseId,
  }, { timeout: 30000 }); // 30s timeout
  return data;
}

export async function applyFixes(cells, reviewResult, apiKey) {
  const { data } = await api.post('/ai/apply-fixes', {
    cells,
    review_result: reviewResult,
    api_key: apiKey,
  });
  return data;
}

// ---- Universal JSON Loader Configuration ----

export async function generateUniversalLoaderConfig(config) {
  const { data } = await api.post('/universal-loader/generate-config', config);
  return data;
}

export async function previewUniversalLoaderTransform(config) {
  const { data } = await api.post('/universal-loader/preview-transform', config);
  return data;
}

export async function generateUniversalLoaderConfigFile(configurations, existingConfigFile = null) {
  const { data } = await api.post('/universal-loader/generate-config-file', {
    configurations,
    existing_config_file: existingConfigFile,
  });
  return data;
}

export async function testUniversalLoaderConfig(config) {
  const { data } = await api.post('/universal-loader/test-config', { config });
  return data;
}

export async function downloadUniversalLoaderConfig(configFile, filename = 'loader_configs.json') {
  const response = await api.post('/universal-loader/download-config',
    { config_file: configFile, filename },
    { responseType: 'blob' }
  );

  // Trigger file download
  const url = window.URL.createObjectURL(response.data);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function deployUniversalLoaderConfig(config) {
  const { data } = await api.post('/universal-loader/deploy-config', config);
  return data;
}

// ---- Warehouse Config Management ----

export async function generateWarehouseSql(config) {
  const { data } = await api.post('/warehouse-config/generate-sql', config);
  return data;
}

export async function saveToWarehouse(config, connectionString) {
  const { data } = await api.post('/warehouse-config/save', {
    config,
    connection_string: connectionString
  });
  return data;
}

export async function listWarehouseConfigs(connectionString) {
  const { data } = await api.post('/warehouse-config/list', {
    connection_string: connectionString
  });
  return data;
}

export async function listWarehouses(workspaceId) {
  const { data } = await api.post('/fabric/warehouses', {
    workspace_id: workspaceId
  });
  return data;
}

export async function listWarehouseSchemas(connectionString) {
  const { data } = await api.post('/fabric/warehouse-schemas', {
    connection_string: connectionString
  });
  return data;
}

export async function deployConfigToLakehouse(config) {
  const { data } = await api.post('/warehouse-config/deploy-to-lakehouse', config);
  return data;
}

// ---- Health ----

export async function healthCheck() {
  const { data } = await api.get('/health');
  return data;
}

export default api;
