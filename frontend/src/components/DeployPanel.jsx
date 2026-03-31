import React, { useState, useEffect } from 'react';
import {
  Download, Rocket, Loader2, CheckCircle2, AlertCircle,
  Cloud, FolderOpen, RefreshCw, ExternalLink
} from 'lucide-react';
import { downloadNotebook, listWorkspaces, testFabricConnection, deployToFabric } from '../services/api';

export default function DeployPanel({ config, cells = [] }) {
  const [tab, setTab] = useState('download'); // download | deploy
  const [workspaces, setWorkspaces] = useState([]);
  const [selectedWorkspace, setSelectedWorkspace] = useState('');
  const [loadingWs, setLoadingWs] = useState(false);
  const [connectionOk, setConnectionOk] = useState(null);

  const [deploying, setDeploying] = useState(false);
  const [deployResult, setDeployResult] = useState(null);
  const [deployError, setDeployError] = useState(null);
  const [downloading, setDownloading] = useState(false);

  const [deployNotebook, setDeployNotebook] = useState(true);
  const [deployPipeline, setDeployPipeline] = useState(true);

  const fetchWorkspaces = async () => {
    setLoadingWs(true);
    try {
      const data = await listWorkspaces();
      setWorkspaces(data.workspaces || []);
    } catch {
      setWorkspaces([]);
    } finally {
      setLoadingWs(false);
    }
  };

  const testConnection = async () => {
    if (!selectedWorkspace) return;
    setConnectionOk(null);
    try {
      const data = await testFabricConnection(selectedWorkspace);
      setConnectionOk(data.success);
    } catch {
      setConnectionOk(false);
    }
  };

  useEffect(() => {
    if (tab === 'deploy' && workspaces.length === 0) {
      fetchWorkspaces();
    }
  }, [tab]);

  const handleDownload = async () => {
    setDownloading(true);
    try {
      await downloadNotebook({
        ...config,
        workspace_id: selectedWorkspace,
        healed_cells: cells.length > 0 ? cells.map(c => ({ title: c.title, code: c.code })) : undefined,
      });
    } catch (err) {
      alert('Download failed: ' + (err.message || 'Unknown error'));
    } finally {
      setDownloading(false);
    }
  };

  const handleDeploy = async () => {
    setDeploying(true);
    setDeployResult(null);
    setDeployError(null);
    try {
      const data = await deployToFabric({
        ...config,
        workspace_id: selectedWorkspace,
        deploy_notebook: deployNotebook,
        deploy_pipeline: deployPipeline,
        healed_cells: cells.length > 0 ? cells.map(c => ({ title: c.title, code: c.code })) : undefined,
      });
      // Check if at least one item actually deployed successfully
      const nbOk = data.notebook?.success;
      const pipeOk = data.pipeline?.success;
      if (nbOk || pipeOk) {
        setDeployResult(data);
      } else {
        const nbMsg = data.notebook?.message || 'Not attempted';
        const pipeMsg = data.pipeline?.message || 'Not attempted';
        setDeployError(`Nothing deployed. Notebook: ${nbMsg}. Pipeline: ${pipeMsg}`);
      }
    } catch (err) {
      setDeployError(err.response?.data?.error || err.message);
    } finally {
      setDeploying(false);
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200">
      <div className="p-4 border-b border-gray-100">
        <h2 className="text-base font-semibold text-gray-900 flex items-center gap-2">
          <Rocket className="w-4 h-4 text-blue-600" /> Download & Deploy
        </h2>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-gray-100">
        <button
          onClick={() => setTab('download')}
          className={`flex-1 py-3 text-sm font-medium text-center transition ${
            tab === 'download' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          <Download className="w-4 h-4 inline mr-1.5" /> Download
        </button>
        <button
          onClick={() => setTab('deploy')}
          className={`flex-1 py-3 text-sm font-medium text-center transition ${
            tab === 'deploy' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          <Cloud className="w-4 h-4 inline mr-1.5" /> Deploy to Fabric
        </button>
      </div>

      <div className="p-5">
        {/* Download Tab */}
        {tab === 'download' && (
          <div className="space-y-4">
            <p className="text-sm text-gray-600">
              Download the generated PySpark notebook (.ipynb) and import it into Microsoft Fabric manually.
            </p>

            <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm text-blue-700">
              <p className="font-medium mb-1">Notebook Contents:</p>
              <ul className="list-disc list-inside text-xs space-y-0.5">
                <li>Parameters cell (overridable from pipeline)</li>
                <li>Read JSON from Lakehouse</li>
                <li>Pandas Quick Preview (for debugging small files)</li>
                <li>Select & flatten {config.selected_columns?.length || 0} columns</li>
                <li>Type casting</li>
                <li>{config.load_mode === 'merge' ? 'Merge (upsert)' : `Write (${config.load_mode})`} to Fabric Warehouse</li>
              </ul>
            </div>

            <button
              onClick={handleDownload}
              disabled={downloading}
              className="w-full py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {downloading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
              Download {config.notebook_name || 'json_loader'}.ipynb
            </button>
          </div>
        )}

        {/* Deploy Tab */}
        {tab === 'deploy' && (
          <div className="space-y-4">
            {/* Workspace Selector */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Fabric Workspace</label>
              <div className="flex gap-2">
                <select
                  value={selectedWorkspace}
                  onChange={(e) => {
                    setSelectedWorkspace(e.target.value);
                    setConnectionOk(null);
                    setDeployResult(null);
                  }}
                  className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500"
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
                <button
                  onClick={testConnection}
                  disabled={!selectedWorkspace}
                  className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm"
                >
                  Test
                </button>
              </div>
              {connectionOk === true && (
                <p className="text-xs text-green-600 mt-1 flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> Connected
                </p>
              )}
              {connectionOk === false && (
                <p className="text-xs text-red-600 mt-1 flex items-center gap-1">
                  <AlertCircle className="w-3 h-3" /> Connection failed
                </p>
              )}
            </div>

            {/* Deploy Options */}
            <div className="space-y-2">
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={deployNotebook}
                  onChange={(e) => setDeployNotebook(e.target.checked)}
                  className="rounded border-gray-300 text-blue-600"
                />
                Deploy Notebook
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={deployPipeline}
                  onChange={(e) => setDeployPipeline(e.target.checked)}
                  className="rounded border-gray-300 text-blue-600"
                />
                Deploy Pipeline (with notebook activity)
              </label>
            </div>

            {/* Deploy Button */}
            <button
              onClick={handleDeploy}
              disabled={!selectedWorkspace || deploying || (!deployNotebook && !deployPipeline)}
              className="w-full py-3 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {deploying ? <Loader2 className="w-4 h-4 animate-spin" /> : <Rocket className="w-4 h-4" />}
              {deploying ? 'Deploying...' : 'Deploy to Fabric'}
            </button>

            {/* Deploy Result */}
            {deployResult && (
              <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                <p className="text-sm font-medium text-green-800 flex items-center gap-2 mb-2">
                  <CheckCircle2 className="w-4 h-4" /> Deployment Successful!
                </p>
                {deployResult.notebook?.success && (
                  <p className="text-xs text-green-700">
                    Notebook: {deployResult.notebook.message}
                  </p>
                )}
                {deployResult.notebook && !deployResult.notebook.success && (
                  <p className="text-xs text-amber-600">
                    Notebook: {deployResult.notebook.message}
                  </p>
                )}
                {deployResult.pipeline?.success && (
                  <p className="text-xs text-green-700">
                    Pipeline: {deployResult.pipeline.message}
                  </p>
                )}
                {deployResult.pipeline && !deployResult.pipeline.success && (
                  <p className="text-xs text-amber-600">
                    Pipeline: {deployResult.pipeline.message}
                  </p>
                )}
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
      </div>
    </div>
  );
}
