import { useState, useEffect } from 'react';
import {
  Download, Copy, Check, AlertCircle,
  FileJson, Table2, Settings2, Loader2, CheckCircle2,
  Cloud, Rocket, RefreshCw, Database, FileCode
} from 'lucide-react';
import * as api from '../services/api';

export default function UniversalLoaderConfig({
  sampleData,
  columnConfig,
  destination
}) {
  const [generatedConfig, setGeneratedConfig] = useState(null);
  const [previewData, setPreviewData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [configName, setConfigName] = useState('');
  const [showPreview, setShowPreview] = useState(false);
  const [configType, setConfigType] = useState('json'); // 'json' or 'warehouse'

  // Deploy state
  const [tab, setTab] = useState('download'); // download | deploy | warehouse
  const [workspaces, setWorkspaces] = useState([]);
  const [selectedWorkspace, setSelectedWorkspace] = useState('');
  const [lakehouseName, setLakehouseName] = useState('IK_Genesys');
  const [targetPath, setTargetPath] = useState('Files/configs/loader_configs.json');
  const [loadingWs, setLoadingWs] = useState(false);
  const [deploying, setDeploying] = useState(false);
  const [deployResult, setDeployResult] = useState(null);
  const [deployError, setDeployError] = useState(null);

  // Lakehouse Table Config state
  const [sqlScript, setSqlScript] = useState('');
  const [loadingSql, setLoadingSql] = useState(false);
  const [sqlCopied, setSqlCopied] = useState(false);

  // Lakehouse selection for deployment
  const [lakehouses, setLakehouses] = useState([]);
  const [selectedLakehouse, setSelectedLakehouse] = useState('');
  const [configSchema, setConfigSchema] = useState('Config'); // Schema for config tables
  const [loadingLakehouses, setLoadingLakehouses] = useState(false);
  const [deployingToLakehouse, setDeployingToLakehouse] = useState(false);
  const [lakehouseDeployResult, setLakehouseDeployResult] = useState(null);
  const [lakehouseDeployError, setLakehouseDeployError] = useState(null);

  // Generate configuration
  const handleGenerateConfig = async () => {
    setLoading(true);
    try {
      const selectedCols = columnConfig.filter(c => c.selected);

      const response = await api.generateUniversalLoaderConfig({
        config_name: configName || destination.target_table || 'new_config',
        source_path: destination.source_path,
        target_table: destination.target_table,
        target_schema: destination.target_schema || 'dbo',
        selected_columns: selectedCols.map(c => ({
          path: c.path,
          name: c.name,
          alias: c.alias || c.name,
          spark_type: c.spark_type,
        })),
        load_mode: destination.load_mode || 'overwrite',
        merge_keys: destination.merge_keys || [],
        is_array: destination.is_array || false,
        multiline: destination.multiline !== false,
        enabled: true,
        schedule_frequency: 'manual',
      });

      setGeneratedConfig(response.config);

      // Auto-preview the transformation
      handlePreviewTransform(response.config);

    } catch (error) {
      console.error('Error generating config:', error);
      alert(`Error: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  // Preview data transformation
  const handlePreviewTransform = async (config) => {
    try {
      const response = await api.previewUniversalLoaderTransform({
        sample_data: sampleData,
        column_mapping: config.column_mapping,
        is_array: config.source.is_array,
      });

      setPreviewData(response.preview || []);
      setShowPreview(true);
    } catch (error) {
      console.error('Error previewing transform:', error);
    }
  };

  // Download config file
  const handleDownload = async () => {
    if (!generatedConfig) return;

    try {
      const configFile = {
        configurations: [generatedConfig]
      };

      const blob = new Blob([JSON.stringify(configFile, null, 2)], {
        type: 'application/json'
      });

      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'loader_configs.json';
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Error downloading config:', error);
      alert(`Error: ${error.message}`);
    }
  };

  // Copy to clipboard
  const handleCopy = () => {
    if (!generatedConfig) return;

    const configFile = {
      configurations: [generatedConfig]
    };

    navigator.clipboard.writeText(JSON.stringify(configFile, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // Fetch workspaces
  const fetchWorkspaces = async () => {
    setLoadingWs(true);
    try {
      const data = await api.listWorkspaces();
      setWorkspaces(data.workspaces || []);
    } catch (error) {
      console.error('Error fetching workspaces:', error);
      setWorkspaces([]);
    } finally {
      setLoadingWs(false);
    }
  };

  // Deploy to Fabric
  const handleDeploy = async () => {
    if (!generatedConfig || !selectedWorkspace || !lakehouseName) return;

    setDeploying(true);
    setDeployResult(null);
    setDeployError(null);

    try {
      const configFile = {
        configurations: [generatedConfig]
      };

      const response = await api.deployUniversalLoaderConfig({
        config_file: configFile,
        workspace_id: selectedWorkspace,
        lakehouse_name: lakehouseName,
        target_path: targetPath,
      });

      if (response.success) {
        setDeployResult(response.message || 'Configuration deployed successfully!');
      } else {
        setDeployError(response.error || 'Deployment failed');
      }
    } catch (error) {
      console.error('Error deploying config:', error);
      setDeployError(error.response?.data?.error || error.message || 'Deployment failed');
    } finally {
      setDeploying(false);
    }
  };

  // Generate SQL script
  const handleGenerateSql = async () => {
    if (!generatedConfig) {
      alert('Please generate configuration first');
      return;
    }

    setLoadingSql(true);
    setLakehouseDeployError(null);
    try {
      const response = await api.generateWarehouseSql({
        config: generatedConfig,
        schema: configSchema
      });
      setSqlScript(response.sql);
    } catch (error) {
      console.error('Error generating SQL:', error);
      alert(`Error generating SQL: ${error.message}`);
    } finally {
      setLoadingSql(false);
    }
  };

  // Copy SQL to clipboard
  const handleCopySql = () => {
    navigator.clipboard.writeText(sqlScript);
    setSqlCopied(true);
    setTimeout(() => setSqlCopied(false), 2000);
  };

  // Fetch lakehouses in selected workspace
  const fetchLakehouses = async (workspaceId) => {
    if (!workspaceId) return;

    setLoadingLakehouses(true);
    try {
      const data = await api.listFabricItems(workspaceId, 'Lakehouse');
      setLakehouses(data.items || []);
    } catch (error) {
      console.error('Error fetching lakehouses:', error);
      setLakehouses([]);
    } finally {
      setLoadingLakehouses(false);
    }
  };

  // Deploy config to lakehouse using Spark SQL
  const handleDeployToLakehouse = async () => {
    if (!generatedConfig) {
      setLakehouseDeployError('Please generate configuration first');
      return;
    }
    if (!selectedWorkspace || !selectedLakehouse) {
      setLakehouseDeployError('Please select workspace and lakehouse');
      return;
    }

    setDeployingToLakehouse(true);
    setLakehouseDeployResult(null);
    setLakehouseDeployError(null);

    try {
      const response = await api.deployConfigToLakehouse({
        config: generatedConfig,
        workspace_id: selectedWorkspace,
        lakehouse_id: selectedLakehouse,
        schema: configSchema,
      });

      if (response.success) {
        // Set the SQL script so it displays below
        if (response.sql) {
          setSqlScript(response.sql);
        }
        // Show success message
        setLakehouseDeployResult(response.message || 'Configuration ready to deploy!');
      } else {
        setLakehouseDeployError(response.error || 'Deployment failed');
      }
    } catch (error) {
      console.error('Error deploying to lakehouse:', error);
      setLakehouseDeployError(error.response?.data?.error || error.message || 'Deployment failed');
    } finally {
      setDeployingToLakehouse(false);
    }
  };


  // Fetch workspaces when switching to deploy tab
  useEffect(() => {
    if (tab === 'deploy' && workspaces.length === 0) {
      fetchWorkspaces();
    }
  }, [tab]);

  // Handle config type changes
  useEffect(() => {
    if (configType === 'json') {
      setTab('download');
    } else if (configType === 'warehouse' && workspaces.length === 0) {
      fetchWorkspaces();
    }
  }, [configType, workspaces.length]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-purple-600 rounded-lg flex items-center justify-center">
              <Settings2 className="w-5 h-5 text-white" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-900">
                Universal JSON Loader Configuration
              </h2>
              <p className="text-sm text-gray-600 mt-1">
                Generate configuration for the Universal JSON Loader
              </p>
            </div>
          </div>
        </div>

        {/* Config Type Selector */}
        <div className="mt-4">
          <label className="block text-sm font-medium text-gray-700 mb-3">
            Configuration Storage Type
          </label>
          <div className="grid grid-cols-2 gap-3">
            <button
              onClick={() => setConfigType('json')}
              className={`p-4 border-2 rounded-lg text-left transition ${
                configType === 'json'
                  ? 'border-purple-600 bg-purple-50'
                  : 'border-gray-200 hover:border-gray-300'
              }`}
            >
              <div className="flex items-center gap-2 mb-1">
                <FileJson className={`w-5 h-5 ${configType === 'json' ? 'text-purple-600' : 'text-gray-400'}`} />
                <span className={`font-medium ${configType === 'json' ? 'text-purple-900' : 'text-gray-700'}`}>
                  JSON File Config (V2)
                </span>
              </div>
              <p className="text-xs text-gray-600">
                Store config in <code className="bg-gray-100 px-1 rounded">Files/configs/loader_configs.json</code> in Lakehouse
              </p>
              <p className="text-xs text-gray-500 mt-1">
                ✓ Easy to version control • ✓ Simple file-based approach
              </p>
            </button>

            <button
              onClick={() => setConfigType('warehouse')}
              className={`p-4 border-2 rounded-lg text-left transition ${
                configType === 'warehouse'
                  ? 'border-green-600 bg-green-50'
                  : 'border-gray-200 hover:border-gray-300'
              }`}
            >
              <div className="flex items-center gap-2 mb-1">
                <Database className={`w-5 h-5 ${configType === 'warehouse' ? 'text-green-600' : 'text-gray-400'}`} />
                <span className={`font-medium ${configType === 'warehouse' ? 'text-green-900' : 'text-gray-700'}`}>
                  Warehouse Tables (V3)
                </span>
              </div>
              <p className="text-xs text-gray-600">
                Store config in <code className="bg-gray-100 px-1 rounded">config.json_loader_configs</code> warehouse tables
              </p>
              <p className="text-xs text-gray-500 mt-1">
                ✓ SQL queryable • ✓ Execution tracking • ✓ Centralized
              </p>
            </button>
          </div>
        </div>

        {/* Config Name Input */}
        <div className="mt-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Configuration Name
          </label>
          <input
            type="text"
            value={configName}
            onChange={(e) => setConfigName(e.target.value)}
            placeholder={destination.target_table || 'my_config'}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent"
          />
          <p className="text-xs text-gray-500 mt-1">
            Unique identifier for this configuration (e.g., "customers_daily", "orders_incremental")
          </p>
        </div>

        {/* Generate Button */}
        <div className="mt-4">
          <button
            onClick={handleGenerateConfig}
            disabled={loading || !destination.target_table}
            className="flex items-center gap-2 px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <FileJson className="w-4 h-4" />
            )}
            Generate Configuration
          </button>
        </div>
      </div>

      {/* Download & Deploy Section */}
      {generatedConfig && (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200">
          <div className="p-4 border-b border-gray-100">
            <h2 className="text-base font-semibold text-gray-900 flex items-center gap-2">
              {configType === 'json' ? (
                <><FileJson className="w-4 h-4 text-purple-600" /> JSON File Config Options</>
              ) : (
                <><Database className="w-4 h-4 text-green-600" /> Warehouse Table Options</>
              )}
            </h2>
          </div>

          {/* Tabs - Conditional based on config type */}
          {configType === 'json' ? (
            <div className="flex border-b border-gray-100">
              <button
                onClick={() => setTab('download')}
                className={`flex-1 py-3 text-sm font-medium text-center transition ${
                  tab === 'download' ? 'text-purple-600 border-b-2 border-purple-600' : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                <Download className="w-4 h-4 inline mr-1.5" /> Download JSON
              </button>
              <button
                onClick={() => setTab('deploy')}
                className={`flex-1 py-3 text-sm font-medium text-center transition ${
                  tab === 'deploy' ? 'text-purple-600 border-b-2 border-purple-600' : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                <Cloud className="w-4 h-4 inline mr-1.5" /> Deploy to Lakehouse
              </button>
            </div>
          ) : (
            <div className="border-b border-gray-100 py-3 px-4 bg-green-50">
              <p className="text-sm text-green-800 flex items-center gap-2">
                <Database className="w-4 h-4" />
                <span className="font-medium">Warehouse Table Configuration</span>
              </p>
            </div>
          )}

          <div className="p-5">
            {/* JSON File Config Options */}
            {configType === 'json' && tab === 'download' && (
              <div className="space-y-4">
                <p className="text-sm text-gray-600">
                  Download the configuration file and upload it manually to your Fabric Lakehouse.
                </p>

                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm text-blue-700">
                  <p className="font-medium mb-1">Next Steps:</p>
                  <ol className="list-decimal list-inside space-y-1 text-xs">
                    <li>Download <code className="bg-blue-100 px-1 rounded">loader_configs.json</code></li>
                    <li>Upload to your Lakehouse at <code className="bg-blue-100 px-1 rounded">Files/configs/</code></li>
                    <li>Upload <code className="bg-blue-100 px-1 rounded">Universal_JSON_Loader_V2.ipynb</code></li>
                    <li>Run with <code className="bg-blue-100 px-1 rounded">config_name = "{configName || destination.target_table || 'new_config'}"</code></li>
                  </ol>
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={handleDownload}
                    className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                  >
                    <Download className="w-4 h-4" />
                    Download JSON
                  </button>

                  <button
                    onClick={handleCopy}
                    className="flex items-center gap-2 px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700"
                  >
                    {copied ? (
                      <><Check className="w-4 h-4" /> Copied!</>
                    ) : (
                      <><Copy className="w-4 h-4" /> Copy</>
                    )}
                  </button>
                </div>
              </div>
            )}

            {/* JSON Deploy Tab */}
            {configType === 'json' && tab === 'deploy' && (
              <div className="space-y-4">
                {/* Workspace Selector */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Fabric Workspace</label>
                  <div className="flex gap-2">
                    <select
                      value={selectedWorkspace}
                      onChange={(e) => {
                        setSelectedWorkspace(e.target.value);
                        setDeployResult(null);
                        setDeployError(null);
                      }}
                      className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                    >
                      <option value="">Select workspace...</option>
                      {workspaces.map((ws) => (
                        <option key={ws.id} value={ws.id}>{ws.displayName}</option>
                      ))}
                    </select>
                    <button
                      onClick={fetchWorkspaces}
                      disabled={loadingWs}
                      className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
                      title="Refresh workspaces"
                    >
                      {loadingWs ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4 text-gray-500" />}
                    </button>
                  </div>
                </div>

                {/* Lakehouse Name */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Lakehouse Name</label>
                  <input
                    type="text"
                    value={lakehouseName}
                    onChange={(e) => setLakehouseName(e.target.value)}
                    placeholder="IK_Genesys"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Name of the Lakehouse where the config file will be uploaded
                  </p>
                </div>

                {/* Target Path */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Target Path in Lakehouse</label>
                  <input
                    type="text"
                    value={targetPath}
                    onChange={(e) => setTargetPath(e.target.value)}
                    placeholder="Files/configs/loader_configs.json"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Path where the config file will be saved (default: Files/configs/loader_configs.json)
                  </p>
                </div>

                {/* Deploy Button */}
                <button
                  onClick={handleDeploy}
                  disabled={!selectedWorkspace || !lakehouseName || deploying}
                  className="w-full py-3 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  {deploying ? <Loader2 className="w-4 h-4 animate-spin" /> : <Rocket className="w-4 h-4" />}
                  {deploying ? 'Deploying...' : 'Deploy to Lakehouse'}
                </button>

                {/* Deploy Success */}
                {deployResult && (
                  <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                    <p className="text-sm font-medium text-green-800 flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4" /> {deployResult}
                    </p>
                  </div>
                )}

                {/* Deploy Error */}
                {deployError && (
                  <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                    <p className="text-sm text-red-700 flex items-center gap-2">
                      <AlertCircle className="w-4 h-4" /> {deployError}
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* Lakehouse Config */}
            {configType === 'warehouse' && (
              <div className="space-y-4">
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                  <div className="flex items-start gap-3">
                    <Database className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
                    <div className="text-sm text-blue-900">
                      <p className="font-medium mb-1">Save Configuration to Lakehouse Tables</p>
                      <p className="text-blue-800">
                        Deploy this configuration to your Lakehouse <code className="bg-blue-100 px-1 rounded">config.json_loader_configs</code> and <code className="bg-blue-100 px-1 rounded">config.json_loader_column_mappings</code> tables, or generate Spark SQL to run manually.
                      </p>
                    </div>
                  </div>
                </div>

                {/* Workspace Selector */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Fabric Workspace</label>
                  <div className="flex gap-2">
                    <select
                      value={selectedWorkspace}
                      onChange={(e) => {
                        setSelectedWorkspace(e.target.value);
                        setSelectedLakehouse('');
                        setLakehouses([]);
                        if (e.target.value) {
                          fetchLakehouses(e.target.value);
                        }
                      }}
                      className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                    >
                      <option value="">Select workspace...</option>
                      {workspaces.map((ws) => (
                        <option key={ws.id} value={ws.id}>{ws.displayName}</option>
                      ))}
                    </select>
                    <button
                      onClick={fetchWorkspaces}
                      disabled={loadingWs}
                      className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
                      title="Refresh workspaces"
                    >
                      {loadingWs ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4 text-gray-500" />}
                    </button>
                  </div>
                </div>

                {/* Lakehouse Selector */}
                {selectedWorkspace && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Lakehouse (where config tables exist)</label>
                    <select
                      value={selectedLakehouse}
                      onChange={(e) => setSelectedLakehouse(e.target.value)}
                      disabled={loadingLakehouses}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                    >
                      <option value="">
                        {loadingLakehouses ? 'Loading lakehouses...' : 'Select lakehouse...'}
                      </option>
                      {lakehouses.map((lh) => (
                        <option key={lh.id} value={lh.id}>{lh.displayName}</option>
                      ))}
                    </select>
                    <p className="text-xs text-gray-500 mt-1">
                      The lakehouse must already have the config tables created ({configSchema}.json_loader_configs, {configSchema}.json_loader_column_mappings)
                    </p>
                  </div>
                )}

                {/* Schema Selector */}
                {selectedWorkspace && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Schema Name</label>
                    <input
                      type="text"
                      value={configSchema}
                      onChange={(e) => setConfigSchema(e.target.value)}
                      placeholder="e.g., Config, config, dbo"
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                    />
                    <p className="text-xs text-gray-500 mt-1">
                      The schema where your config tables are located (case-sensitive)
                    </p>
                  </div>
                )}

                {/* Action Buttons */}
                <div className="flex gap-3">
                  {/* Generate SQL Button */}
                  <button
                    onClick={handleGenerateSql}
                    disabled={loadingSql}
                    className="flex-1 py-3 bg-gray-600 text-white rounded-lg font-medium hover:bg-gray-700 disabled:opacity-50 flex items-center justify-center gap-2"
                  >
                    {loadingSql ? (
                      <><Loader2 className="w-4 h-4 animate-spin" /> Generating...</>
                    ) : (
                      <><FileCode className="w-4 h-4" /> Generate SQL</>
                    )}
                  </button>

                  {/* Deploy to Lakehouse Button */}
                  <button
                    onClick={handleDeployToLakehouse}
                    disabled={!generatedConfig || !selectedWorkspace || !selectedLakehouse || deployingToLakehouse}
                    className="flex-1 py-3 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 disabled:opacity-50 flex items-center justify-center gap-2"
                  >
                    {deployingToLakehouse ? (
                      <><Loader2 className="w-4 h-4 animate-spin" /> Deploying...</>
                    ) : (
                      <><Rocket className="w-4 h-4" /> Deploy to Lakehouse</>
                    )}
                  </button>
                </div>

                {/* Deploy Success */}
                {lakehouseDeployResult && (
                  <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                    <p className="text-sm font-medium text-green-800 flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4" /> {lakehouseDeployResult}
                    </p>
                  </div>
                )}

                {/* Deploy Error */}
                {lakehouseDeployError && (
                  <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                    <p className="text-sm text-red-700 flex items-center gap-2">
                      <AlertCircle className="w-4 h-4" /> {lakehouseDeployError}
                    </p>
                  </div>
                )}

                {/* SQL Display */}
                {sqlScript && (
                  <>
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <label className="block text-sm font-medium text-gray-700">Generated SQL Script</label>
                        <button
                          onClick={handleCopySql}
                          className="flex items-center gap-2 px-3 py-1.5 text-sm bg-gray-600 text-white rounded-lg hover:bg-gray-700"
                        >
                          {sqlCopied ? (
                            <><Check className="w-4 h-4" /> Copied!</>
                          ) : (
                            <><Copy className="w-4 h-4" /> Copy SQL</>
                          )}
                        </button>
                      </div>

                      <pre className="bg-gray-900 text-gray-100 p-4 rounded-lg overflow-x-auto text-xs font-mono max-h-96 overflow-y-auto">
                        {sqlScript}
                      </pre>
                    </div>

                    <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                      <div className="flex items-start gap-3">
                        <AlertCircle className="w-5 h-5 text-yellow-600 flex-shrink-0 mt-0.5" />
                        <div className="text-sm text-yellow-900">
                          <p className="font-medium mb-2">How to use this SQL:</p>
                          <ol className="list-decimal list-inside space-y-1 text-yellow-800">
                            <li>Copy the SQL script above</li>
                            <li>Open your Fabric Warehouse in the Fabric portal</li>
                            <li>Open a new SQL query window</li>
                            <li>Paste and execute the SQL script</li>
                            <li>Use the <code className="bg-yellow-100 px-1 rounded">Universal_JSON_Loader_V3_Warehouse_Config.ipynb</code> notebook to run this config</li>
                          </ol>
                        </div>
                      </div>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Generated Config Display */}
      {generatedConfig && (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-gray-900 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-green-600" />
              Generated Configuration
            </h3>
          </div>

          <pre className="bg-gray-50 p-4 rounded-lg overflow-x-auto text-xs font-mono border border-gray-200">
            {JSON.stringify({ configurations: [generatedConfig] }, null, 2)}
          </pre>

          {/* Configuration Summary */}
          <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-gray-600">Source:</span>
              <span className="ml-2 font-medium text-gray-900">
                {generatedConfig.source.path}
              </span>
            </div>
            <div>
              <span className="text-gray-600">Target:</span>
              <span className="ml-2 font-medium text-gray-900">
                {generatedConfig.target.schema}.{generatedConfig.target.table}
              </span>
            </div>
            <div>
              <span className="text-gray-600">Load Mode:</span>
              <span className="ml-2 font-medium text-gray-900 capitalize">
                {generatedConfig.load_strategy.mode}
              </span>
            </div>
            <div>
              <span className="text-gray-600">Columns:</span>
              <span className="ml-2 font-medium text-gray-900">
                {generatedConfig.column_mapping.length}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Data Preview */}
      {showPreview && previewData.length > 0 && (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-gray-900 flex items-center gap-2">
              <Table2 className="w-4 h-4 text-blue-600" />
              Transformation Preview
            </h3>
            <span className="text-xs text-gray-500">
              {previewData.length} rows
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-sm">
              <thead className="bg-gray-50">
                <tr>
                  {Object.keys(previewData[0] || {}).map((key) => (
                    <th
                      key={key}
                      className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider"
                    >
                      {key}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {previewData.map((row, idx) => (
                  <tr key={idx} className="hover:bg-gray-50">
                    {Object.values(row).map((value, vidx) => (
                      <td key={vidx} className="px-3 py-2 whitespace-nowrap text-gray-900">
                        {value === null ? (
                          <span className="text-gray-400 italic">null</span>
                        ) : typeof value === 'object' ? (
                          <span className="text-xs text-gray-600">
                            {JSON.stringify(value)}
                          </span>
                        ) : (
                          String(value)
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Instructions */}
      {generatedConfig && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-blue-900">
              <p className="font-medium mb-2">Next Steps:</p>
              {configType === 'json' ? (
                <ol className="list-decimal list-inside space-y-1 text-blue-800">
                  <li>Download the generated <code className="bg-blue-100 px-1 rounded">loader_configs.json</code></li>
                  <li>Upload it to your Lakehouse at <code className="bg-blue-100 px-1 rounded">Files/configs/</code></li>
                  <li>Upload the <code className="bg-blue-100 px-1 rounded">Universal_JSON_Loader_V2.ipynb</code> notebook</li>
                  <li>Run the notebook with <code className="bg-blue-100 px-1 rounded">config_name = "{configName || destination.target_table || 'new_config'}"</code></li>
                </ol>
              ) : (
                <ol className="list-decimal list-inside space-y-1 text-blue-800">
                  <li>Save the configuration to warehouse tables (using connection string or SQL script)</li>
                  <li>Upload the <code className="bg-blue-100 px-1 rounded">Universal_JSON_Loader_V3_Warehouse_Config.ipynb</code> notebook</li>
                  <li>Attach your warehouse to the notebook</li>
                  <li>Run the notebook with <code className="bg-blue-100 px-1 rounded">config_name = "{configName || destination.target_table || 'new_config'}"</code></li>
                </ol>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
