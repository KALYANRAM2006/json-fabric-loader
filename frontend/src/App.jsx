import React, { useState, useCallback, useEffect, useMemo } from 'react';
import {
  FileJson, TreePine, Settings, Code, Rocket,
  ChevronRight, CheckCircle2, Loader2, Settings2
} from 'lucide-react';
import JsonInput from './components/JsonInput';
import SchemaTree from './components/SchemaTree';
import ColumnMapper from './components/ColumnMapper';
import DestinationConfig from './components/DestinationConfig';
import NotebookPreview from './components/NotebookPreview';
import DeployPanel from './components/DeployPanel';
import NotebookHealer from './components/NotebookHealer';
import AiChat from './components/AiChat';
import UniversalLoaderConfig from './components/UniversalLoaderConfig';
import { healthCheck } from './services/api';

const STEPS = [
  { id: 'input', label: 'JSON Input', icon: FileJson },
  { id: 'schema', label: 'Select Columns', icon: TreePine },
  { id: 'configure', label: 'Configure', icon: Settings },
  { id: 'preview', label: 'Preview & Deploy', icon: Rocket },
];

export default function App() {
  const [step, setStep] = useState(0);
  const [backendOk, setBackendOk] = useState(null);

  // Shared state
  const [schema, setSchema] = useState(null);
  const [sampleData, setSampleData] = useState(null);
  const [stats, setStats] = useState(null);
  const [rawJson, setRawJson] = useState('');

  const [selectedColumns, setSelectedColumns] = useState([]);
  const [columnConfig, setColumnConfig] = useState([]); // with alias/type overrides

  const [destination, setDestination] = useState({
    source_path: '',
    source_type: 'lakehouse',
    lakehouse_name: '',
    target_schema: 'dbo',
    target_table: '',
    load_mode: 'overwrite',
    merge_keys: [],
    notebook_name: 'json_loader',
    multiline: true,
    is_array: false,
  });

  const [schedule, setSchedule] = useState({
    enabled: false,
    frequency: 'Day',
    interval: 1,
    start_time: '',
  });

  const [previewCells, setPreviewCells] = useState([]);
  const [deployMode, setDeployMode] = useState('notebook'); // 'notebook' or 'universal-loader'

  // Health check
  useEffect(() => {
    healthCheck()
      .then(() => setBackendOk(true))
      .catch(() => setBackendOk(false));
  }, []);

  // When schema is parsed, auto-select all leaf columns
  const handleSchemaParsed = useCallback((data) => {
    setSchema(data.schema);
    setSampleData(data.sample);
    setStats(data.stats);
    // Collect all leaf nodes
    const leaves = [];
    const walk = (nodes, parentPath = '') => {
      nodes.forEach((n) => {
        if (n.children && n.children.length > 0) {
          walk(n.children, n.path);
        } else {
          leaves.push({
            id: n.id,
            path: n.path,
            name: n.name,
            alias: n.name,
            type: n.type,
            spark_type: n.spark_type,
            fabric_type: n.fabric_type,
            sample_value: n.sample_value,
            selected: true,
          });
        }
      });
    };
    walk(data.schema);
    setSelectedColumns(leaves);
    setColumnConfig(leaves);
    setStep(1);
  }, []);

  // Build notebook config from current state
  const getNotebookConfig = useCallback(() => {
    const cols = columnConfig.filter((c) => c.selected);
    return {
      ...destination,
      selected_columns: cols.map((c) => ({
        path: c.path,
        name: c.name,
        alias: c.alias || c.name,
        spark_type: c.spark_type,
        fabric_type: c.fabric_type,
      })),
      schedule: schedule.enabled ? schedule : undefined,
    };
  }, [columnConfig, destination, schedule]);

  // Build context object for AI chat
  const aiContext = useMemo(() => {
    const selectedCols = columnConfig.filter((c) => c.selected);
    const schemaSummary = schema
      ? schema.map((n) => `${n.name} (${n.type}${n.children ? `, ${n.children.length} children` : ''})`).join(', ')
      : '';
    return {
      step,
      stats,
      schema_summary: schemaSummary,
      selected_columns: selectedCols.map((c) => ({
        path: c.path,
        name: c.alias || c.name,
        spark_type: c.spark_type,
        type: c.type,
      })),
      destination,
    };
  }, [step, stats, schema, columnConfig, destination]);

  const canAdvance = () => {
    if (step === 0) return !!schema;
    if (step === 1) return columnConfig.some((c) => c.selected);
    if (step === 2) return destination.target_table.trim() !== '';
    return true;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-blue-600 rounded-lg flex items-center justify-center">
              <FileJson className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-gray-900">JSON → Fabric Pipeline Builder</h1>
              <p className="text-xs text-gray-500">Parse JSON • Pick Columns • Generate PySpark • Deploy to Fabric</p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <span className={`w-2 h-2 rounded-full ${backendOk === true ? 'bg-green-500' : backendOk === false ? 'bg-red-500' : 'bg-yellow-500 animate-pulse'}`} />
            <span className="text-gray-500">{backendOk === true ? 'Backend Connected' : backendOk === false ? 'Backend Offline' : 'Connecting...'}</span>
          </div>
        </div>
      </header>

      {/* Step Indicator */}
      <div className="max-w-7xl mx-auto px-4 py-4">
        <nav className="flex items-center gap-1">
          {STEPS.map((s, i) => {
            const Icon = s.icon;
            const isActive = i === step;
            const isDone = i < step;
            return (
              <React.Fragment key={s.id}>
                {i > 0 && (
                  <ChevronRight className={`w-4 h-4 ${isDone ? 'text-green-500' : 'text-gray-300'}`} />
                )}
                <button
                  onClick={() => i <= step && setStep(i)}
                  disabled={i > step}
                  className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium transition
                    ${isActive ? 'bg-blue-600 text-white shadow' : ''}
                    ${isDone ? 'bg-green-100 text-green-700 hover:bg-green-200' : ''}
                    ${!isActive && !isDone ? 'bg-gray-100 text-gray-400 cursor-not-allowed' : ''}
                    ${isDone ? 'cursor-pointer' : ''}
                  `}
                >
                  {isDone ? <CheckCircle2 className="w-4 h-4" /> : <Icon className="w-4 h-4" />}
                  {s.label}
                </button>
              </React.Fragment>
            );
          })}
        </nav>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 pb-8">
        {step === 0 && (
          <JsonInput
            onParsed={handleSchemaParsed}
            rawJson={rawJson}
            setRawJson={setRawJson}
          />
        )}

        {step === 1 && (
          <div className="space-y-6">
            <SchemaTree
              schema={schema}
              sampleData={sampleData}
              stats={stats}
              columnConfig={columnConfig}
              setColumnConfig={setColumnConfig}
            />
            <ColumnMapper
              columnConfig={columnConfig}
              setColumnConfig={setColumnConfig}
            />
          </div>
        )}

        {step === 2 && (
          <DestinationConfig
            destination={destination}
            setDestination={setDestination}
            schedule={schedule}
            setSchedule={setSchedule}
            columnConfig={columnConfig}
          />
        )}

        {step === 3 && (
          <div className="space-y-6">
            {/* Mode Selector */}
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
              <div className="flex gap-3">
                <button
                  onClick={() => setDeployMode('notebook')}
                  className={`flex-1 py-3 px-4 rounded-lg font-medium transition ${
                    deployMode === 'notebook'
                      ? 'bg-blue-600 text-white shadow-sm'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  <div className="flex items-center justify-center gap-2">
                    <Code className="w-4 h-4" />
                    <span>Generate & Deploy Notebook</span>
                  </div>
                  <p className="text-xs mt-1 opacity-90">
                    Create a custom PySpark notebook for this specific JSON file
                  </p>
                </button>
                <button
                  onClick={() => setDeployMode('universal-loader')}
                  className={`flex-1 py-3 px-4 rounded-lg font-medium transition ${
                    deployMode === 'universal-loader'
                      ? 'bg-purple-600 text-white shadow-sm'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  <div className="flex items-center justify-center gap-2">
                    <Settings2 className="w-4 h-4" />
                    <span>Universal JSON Loader Config</span>
                  </div>
                  <p className="text-xs mt-1 opacity-90">
                    Generate configuration for the Universal JSON Loader
                  </p>
                </button>
              </div>
            </div>

            {/* Notebook Mode */}
            {deployMode === 'notebook' && (
              <>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <NotebookPreview config={getNotebookConfig()} onCellsLoaded={setPreviewCells} externalCells={previewCells} />
                  <DeployPanel config={getNotebookConfig()} cells={previewCells} />
                </div>
                <NotebookHealer
                  cells={previewCells}
                  config={getNotebookConfig()}
                  onHealComplete={(healedCells, healResult) => {
                    console.log('Heal/edit applied:', healResult?.summary || 'Manual edit');
                    // Always update preview cells — covers both AI healing and manual edits
                    setPreviewCells(healedCells);
                  }}
                />
              </>
            )}

            {/* Universal Loader Mode */}
            {deployMode === 'universal-loader' && (
              <UniversalLoaderConfig
                schema={schema}
                sampleData={sampleData}
                columnConfig={columnConfig}
                destination={destination}
              />
            )}
          </div>
        )}

        {/* Navigation */}
        <div className="flex justify-between mt-6">
          <button
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            disabled={step === 0}
            className="px-4 py-2 text-sm font-medium text-gray-600 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-40 disabled:cursor-not-allowed"
          >
            ← Back
          </button>
          {step < STEPS.length - 1 && (
            <button
              onClick={() => setStep((s) => Math.min(STEPS.length - 1, s + 1))}
              disabled={!canAdvance()}
              className="px-5 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2"
            >
              Next <ChevronRight className="w-4 h-4" />
            </button>
          )}
        </div>
      </main>
      {/* AI Chat */}
      <AiChat appContext={aiContext} cells={previewCells} onCellsUpdate={setPreviewCells} />
    </div>
  );
}
