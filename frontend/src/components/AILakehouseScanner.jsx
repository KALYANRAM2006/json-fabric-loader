import React, { useState, useEffect } from 'react';
import {
  Brain, Folder, Database, FolderTree, Loader2, CheckCircle2,
  AlertCircle, Sparkles, ChevronRight, ChevronDown, RefreshCw,
  Info, AlertTriangle, Check, X
} from 'lucide-react';
import * as api from '../services/api';

export default function AILakehouseScanner({ onParsed }) {
  const [workspaces, setWorkspaces] = useState([]);
  const [lakehouses, setLakehouses] = useState([]);
  const [folders, setFolders] = useState([]);

  const [selectedWorkspace, setSelectedWorkspace] = useState('');
  const [selectedLakehouse, setSelectedLakehouse] = useState('');
  const [currentPath, setCurrentPath] = useState('Files');
  const [selectedPaths, setSelectedPaths] = useState([]);

  const [maxFiles, setMaxFiles] = useState(50);
  const [sampleSize, setSampleSize] = useState(10);
  const [recursive, setRecursive] = useState(false);
  const [apiKey, setApiKey] = useState('');

  const [loading, setLoading] = useState(false);
  const [loadingWorkspaces, setLoadingWorkspaces] = useState(false);
  const [loadingLakehouses, setLoadingLakehouses] = useState(false);
  const [loadingFolders, setLoadingFolders] = useState(false);

  const [aiResults, setAiResults] = useState(null);
  const [error, setError] = useState(null);
  const [expandedCategories, setExpandedCategories] = useState(new Set(['all']));

  // Load API key from localStorage
  useEffect(() => {
    const savedKey = localStorage.getItem('claude_api_key');
    if (savedKey) setApiKey(savedKey);
  }, []);

  // Load workspaces on mount
  useEffect(() => {
    fetchWorkspaces();
  }, []);

  // Load lakehouses when workspace selected
  useEffect(() => {
    if (selectedWorkspace) {
      fetchLakehouses();
    }
  }, [selectedWorkspace]);

  // Load folders when lakehouse selected
  useEffect(() => {
    if (selectedWorkspace && selectedLakehouse) {
      fetchFolders(currentPath);
    }
  }, [selectedWorkspace, selectedLakehouse, currentPath]);

  const fetchWorkspaces = async () => {
    setLoadingWorkspaces(true);
    try {
      const data = await api.listWorkspaces();
      setWorkspaces(data.workspaces || []);
    } catch (err) {
      console.error('Failed to load workspaces:', err);
    } finally {
      setLoadingWorkspaces(false);
    }
  };

  const fetchLakehouses = async () => {
    setLoadingLakehouses(true);
    try {
      const data = await api.listLakehouses(selectedWorkspace);
      setLakehouses(data.lakehouses || []);
    } catch (err) {
      console.error('Failed to load lakehouses:', err);
    } finally {
      setLoadingLakehouses(false);
    }
  };

  const fetchFolders = async (path) => {
    setLoadingFolders(true);
    try {
      const data = await api.listLakehouseFolders(selectedWorkspace, selectedLakehouse, path);
      setFolders(data.folders || []);
    } catch (err) {
      console.error('Failed to load folders:', err);
      setFolders([]);
    } finally {
      setLoadingFolders(false);
    }
  };

  const handleFolderClick = (folderPath) => {
    setCurrentPath(folderPath);
  };

  const handlePathBack = () => {
    const parts = currentPath.split('/');
    if (parts.length > 1) {
      parts.pop();
      setCurrentPath(parts.join('/') || 'Files');
    }
  };

  const addToSelectedPaths = () => {
    if (currentPath && !selectedPaths.includes(currentPath)) {
      setSelectedPaths([...selectedPaths, currentPath]);
    }
  };

  const removeSelectedPath = (path) => {
    setSelectedPaths(selectedPaths.filter(p => p !== path));
  };

  const handleScan = async () => {
    if (!selectedWorkspace || !selectedLakehouse || selectedPaths.length === 0) {
      setError('Please select workspace, lakehouse, and at least one path');
      return;
    }

    if (!apiKey) {
      setError('Please provide Claude API key for AI analysis');
      return;
    }

    setLoading(true);
    setError(null);
    setAiResults(null);

    try {
      // Save API key
      localStorage.setItem('claude_api_key', apiKey);

      const result = await api.aiScanLakehouse({
        workspace_id: selectedWorkspace,
        lakehouse_name: selectedLakehouse,
        path: selectedPaths.join(','),
        max_files: maxFiles,
        sample_size: sampleSize,
        recursive: recursive,
        api_key: apiKey
      });

      setAiResults(result);

      // Pass results to parent (as if user uploaded JSON)
      if (result.schema) {
        onParsed({
          schema: result.schema,
          sample_data: result.sample,
          stats: result.stats
        });
      }

    } catch (err) {
      setError(err.response?.data?.error || err.message || 'AI scan failed');
    } finally {
      setLoading(false);
    }
  };

  const toggleCategory = (category) => {
    const newExpanded = new Set(expandedCategories);
    if (newExpanded.has(category)) {
      newExpanded.delete(category);
    } else {
      newExpanded.add(category);
    }
    setExpandedCategories(newExpanded);
  };

  const getRecommendationBadge = (recommendation) => {
    switch (recommendation) {
      case 'essential':
        return <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded-full font-medium">Essential</span>;
      case 'optional':
        return <span className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs rounded-full font-medium">Optional</span>;
      case 'skip':
        return <span className="px-2 py-0.5 bg-gray-100 text-gray-700 text-xs rounded-full font-medium">Skip</span>;
      default:
        return null;
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200">
      <div className="p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-blue-500 rounded-lg flex items-center justify-center">
            <Brain className="w-6 h-6 text-white" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
              AI-Powered Lakehouse Scanner
              <Sparkles className="w-4 h-4 text-purple-500" />
            </h2>
            <p className="text-sm text-gray-500">
              Scan multiple files and get AI recommendations on which fields to include
            </p>
          </div>
        </div>

        {/* Configuration Section */}
        <div className="space-y-4 mb-6">
          {/* Workspace Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Fabric Workspace
            </label>
            <div className="flex gap-2">
              <select
                value={selectedWorkspace}
                onChange={(e) => {
                  setSelectedWorkspace(e.target.value);
                  setSelectedLakehouse('');
                  setSelectedPaths([]);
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
                disabled={loadingWorkspaces}
                className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
                title="Refresh workspaces"
              >
                {loadingWorkspaces ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4 text-gray-500" />}
              </button>
            </div>
          </div>

          {/* Lakehouse Selection */}
          {selectedWorkspace && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Lakehouse
              </label>
              <select
                value={selectedLakehouse}
                onChange={(e) => {
                  setSelectedLakehouse(e.target.value);
                  setCurrentPath('Files');
                  setSelectedPaths([]);
                }}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                disabled={loadingLakehouses}
              >
                <option value="">Select lakehouse...</option>
                {lakehouses.map((lh) => (
                  <option key={lh.id} value={lh.displayName}>{lh.displayName}</option>
                ))}
              </select>
            </div>
          )}

          {/* Path Input */}
          {selectedWorkspace && selectedLakehouse && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1 flex items-center gap-2">
                <FolderTree className="w-4 h-4" />
                Folder Path
              </label>

              {/* Manual Path Input */}
              <div className="flex gap-2 mb-2">
                <input
                  type="text"
                  value={currentPath}
                  onChange={(e) => setCurrentPath(e.target.value)}
                  placeholder="Genesys/conversations/20260311"
                  className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm font-mono focus:ring-2 focus:ring-purple-500"
                />
                <button
                  onClick={addToSelectedPaths}
                  className="px-4 py-2 bg-purple-600 text-white rounded-lg text-sm font-medium hover:bg-purple-700 whitespace-nowrap"
                >
                  + Add Path
                </button>
              </div>

              <p className="text-xs text-gray-500 mb-3">
                💡 Example: <code className="bg-gray-100 px-1 rounded">Genesys/conversations/20260311</code> or browse below
              </p>

              {/* Folder Browser (Optional) */}
              <div className="border border-gray-200 rounded-lg p-2 bg-gray-50">
                <div className="flex items-center gap-2 mb-2 text-sm">
                  <button
                    onClick={handlePathBack}
                    disabled={currentPath === 'Files'}
                    className="px-2 py-1 text-blue-600 hover:bg-blue-50 rounded disabled:opacity-50 disabled:cursor-not-allowed text-xs"
                  >
                    ← Back
                  </button>
                  <span className="text-gray-600 font-mono text-xs">{currentPath}</span>
                  <button
                    onClick={() => fetchFolders(currentPath)}
                    disabled={loadingFolders}
                    className="ml-auto px-2 py-1 border border-gray-300 rounded hover:bg-gray-50"
                    title="Refresh folders"
                  >
                    {loadingFolders ? <Loader2 className="w-3 h-3 animate-spin" /> : <RefreshCw className="w-3 h-3 text-gray-500" />}
                  </button>
                </div>

                {/* Folder List */}
                <div className="border border-gray-200 rounded-lg max-h-32 overflow-y-auto bg-white">
                  {loadingFolders ? (
                    <div className="p-3 text-center text-gray-500">
                      <Loader2 className="w-4 h-4 animate-spin mx-auto" />
                    </div>
                  ) : folders.length === 0 ? (
                    <div className="p-3 text-center text-gray-500 text-xs">
                      No subfolders found. You can type the path above manually.
                    </div>
                  ) : (
                    folders.map((folder) => (
                      <button
                        key={folder.path}
                        onClick={() => handleFolderClick(folder.path)}
                        className="w-full px-3 py-2 hover:bg-gray-50 flex items-center gap-2 text-xs text-left border-b border-gray-100 last:border-0"
                      >
                        <Folder className="w-3 h-3 text-blue-500" />
                        <span>{folder.name}</span>
                        <ChevronRight className="w-3 h-3 ml-auto text-gray-400" />
                      </button>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Selected Paths */}
          {selectedPaths.length > 0 && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Selected Paths ({selectedPaths.length})
              </label>
              <div className="space-y-1">
                {selectedPaths.map((path) => (
                  <div key={path} className="flex items-center gap-2 bg-purple-50 px-3 py-2 rounded-lg text-sm">
                    <Database className="w-4 h-4 text-purple-600" />
                    <span className="flex-1 font-mono text-purple-900">{path}</span>
                    <button
                      onClick={() => removeSelectedPath(path)}
                      className="text-purple-600 hover:text-purple-800"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Scan Options */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Max Files: {maxFiles}
              </label>
              <input
                type="range"
                min="10"
                max="100"
                step="10"
                value={maxFiles}
                onChange={(e) => setMaxFiles(Number(e.target.value))}
                className="w-full"
              />
              <span className="text-xs text-gray-500">Maximum files to list</span>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Sample Size: {sampleSize}
              </label>
              <input
                type="range"
                min="5"
                max="20"
                step="5"
                value={sampleSize}
                onChange={(e) => setSampleSize(Number(e.target.value))}
                className="w-full"
              />
              <span className="text-xs text-gray-500">Files to analyze with AI</span>
            </div>
          </div>

          {/* Recursive Option */}
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={recursive}
              onChange={(e) => setRecursive(e.target.checked)}
              className="rounded border-gray-300 text-purple-600"
            />
            <span>Scan subdirectories recursively</span>
          </label>

          {/* Claude API Key */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Claude API Key
            </label>
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="sk-ant-..."
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
            />
            <p className="text-xs text-gray-500 mt-1">
              Your API key is stored locally and used for AI analysis
            </p>
          </div>

          {/* Scan Button */}
          <button
            onClick={handleScan}
            disabled={loading || !selectedWorkspace || !selectedLakehouse || selectedPaths.length === 0 || !apiKey}
            className="w-full py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-lg font-medium hover:from-purple-700 hover:to-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Scanning with AI...
              </>
            ) : (
              <>
                <Brain className="w-5 h-5" />
                Start AI Scan
              </>
            )}
          </button>
        </div>

        {/* Error Display */}
        {error && (
          <div className="mb-4 flex items-start gap-2 text-red-600 bg-red-50 border border-red-200 rounded-lg p-3 text-sm">
            <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* AI Results */}
        {aiResults && (
          <div className="space-y-4 border-t border-gray-200 pt-6">
            {/* Success Header */}
            <div className="flex items-center gap-2 text-green-600 bg-green-50 border border-green-200 rounded-lg p-3">
              <CheckCircle2 className="w-5 h-5" />
              <span className="font-medium">AI Analysis Complete!</span>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-3 gap-4">
              <div className="bg-blue-50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-blue-600">
                  {aiResults.stats?.files_sampled || 0}
                </div>
                <div className="text-xs text-blue-700">Files Analyzed</div>
              </div>
              <div className="bg-purple-50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-purple-600">
                  {aiResults.stats?.unique_fields || 0}
                </div>
                <div className="text-xs text-purple-700">Unique Fields</div>
              </div>
              <div className="bg-green-50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-green-600">
                  {aiResults.stats?.total_files_found || 0}
                </div>
                <div className="text-xs text-green-700">Total Files Found</div>
              </div>
            </div>

            {/* AI Summary */}
            {aiResults.ai_summary && (
              <div className="bg-gradient-to-r from-purple-50 to-blue-50 border border-purple-200 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-2">
                  <Sparkles className="w-5 h-5 text-purple-600" />
                  <h3 className="font-semibold text-gray-900">AI Insights</h3>
                </div>
                <div className="text-sm text-gray-700 whitespace-pre-wrap">
                  {aiResults.ai_summary}
                </div>
              </div>
            )}

            {/* AI Insights */}
            {aiResults.ai_insights && (
              <>
                {aiResults.ai_insights.insights && aiResults.ai_insights.insights.length > 0 && (
                  <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <Info className="w-4 h-4 text-blue-600" />
                      <h4 className="font-medium text-blue-900">Key Insights</h4>
                    </div>
                    <ul className="space-y-1">
                      {aiResults.ai_insights.insights.map((insight, idx) => (
                        <li key={idx} className="text-sm text-blue-800 flex items-start gap-2">
                          <span className="text-blue-400 mt-1">•</span>
                          <span>{insight}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {aiResults.ai_insights.warnings && aiResults.ai_insights.warnings.length > 0 && (
                  <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <AlertTriangle className="w-4 h-4 text-amber-600" />
                      <h4 className="font-medium text-amber-900">Warnings</h4>
                    </div>
                    <ul className="space-y-1">
                      {aiResults.ai_insights.warnings.map((warning, idx) => (
                        <li key={idx} className="text-sm text-amber-800 flex items-start gap-2">
                          <span className="text-amber-400 mt-1">⚠</span>
                          <span>{warning}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </>
            )}

            {/* Field Categories */}
            {aiResults.ai_insights?.field_categories && (
              <div>
                <h3 className="font-semibold text-gray-900 mb-3">AI-Organized Fields</h3>
                {Object.entries(aiResults.ai_insights.field_categories).map(([category, fields]) => (
                  <div key={category} className="mb-2 border border-gray-200 rounded-lg">
                    <button
                      onClick={() => toggleCategory(category)}
                      className="w-full px-4 py-2 flex items-center gap-2 hover:bg-gray-50 rounded-lg"
                    >
                      {expandedCategories.has(category) ? (
                        <ChevronDown className="w-4 h-4 text-gray-500" />
                      ) : (
                        <ChevronRight className="w-4 h-4 text-gray-500" />
                      )}
                      <span className="font-medium text-gray-900">{category}</span>
                      <span className="text-xs text-gray-500">({fields.length})</span>
                    </button>
                    {expandedCategories.has(category) && (
                      <div className="px-4 pb-3 space-y-1">
                        {fields.map((field) => {
                          const fieldNode = aiResults.schema?.find(f => f.name === field || f.path === field);
                          return (
                            <div key={field} className="flex items-center gap-2 text-sm py-1">
                              {fieldNode?.selected ? (
                                <Check className="w-4 h-4 text-green-500" />
                              ) : (
                                <X className="w-4 h-4 text-gray-300" />
                              )}
                              <span className="font-mono text-gray-700">{field}</span>
                              {fieldNode?.ai_recommendation && getRecommendationBadge(fieldNode.ai_recommendation)}
                              {fieldNode?.ai_description && (
                                <span className="text-xs text-gray-500 ml-2" title={fieldNode.ai_description}>
                                  <Info className="w-3 h-3 inline" />
                                </span>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            {/* Continue Button */}
            <div className="flex justify-end">
              <button
                onClick={() => {
                  // Results already passed to parent via onParsed
                  // This just provides visual confirmation
                }}
                className="px-6 py-2 bg-purple-600 text-white rounded-lg font-medium hover:bg-purple-700 flex items-center gap-2"
              >
                <CheckCircle2 className="w-4 h-4" />
                Schema Ready - Continue to Next Step
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
