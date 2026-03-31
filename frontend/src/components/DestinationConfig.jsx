import React from 'react';
import {
  Database, Clock, Key, Table2, ArrowRight,
  FolderOpen, Warehouse, FileJson, Plus, Columns3
} from 'lucide-react';
import ColumnMapper from './ColumnMapper';

const LOAD_MODES = [
  { value: 'overwrite', label: 'Overwrite', desc: 'Drop & recreate table each run' },
  { value: 'append', label: 'Append', desc: 'Add new rows, keep existing data' },
  { value: 'merge', label: 'Merge (Upsert)', desc: 'Update matching rows, insert new ones' },
];

export default function DestinationConfig({ destination, setDestination, schedule, setSchedule, columnConfig }) {
  const update = (field, value) => setDestination((prev) => ({ ...prev, [field]: value }));

  const selectedCols = columnConfig.filter((c) => c.selected);

  const toggleMergeKey = (alias) => {
    setDestination((prev) => {
      const keys = prev.merge_keys.includes(alias)
        ? prev.merge_keys.filter((k) => k !== alias)
        : [...prev.merge_keys, alias];
      return { ...prev, merge_keys: keys };
    });
  };

  return (
    <div className="space-y-6">
      {/* Column Mapping */}
      <ColumnMapper columnConfig={columnConfig} setColumnConfig={() => {}} />

      {/* Source → Destination Flow Indicator */}
      <div className="flex items-center justify-center gap-3 py-2">
        <div className="flex items-center gap-2 px-4 py-2 bg-emerald-50 border border-emerald-200 rounded-lg">
          <FolderOpen className="w-4 h-4 text-emerald-600" />
          <span className="text-sm font-medium text-emerald-700">Fabric Lakehouse</span>
          <span className="text-xs text-emerald-500">(Source)</span>
        </div>
        <ArrowRight className="w-5 h-5 text-gray-400" />
        <div className="flex items-center gap-2 px-4 py-2 bg-blue-50 border border-blue-200 rounded-lg">
          <Warehouse className="w-4 h-4 text-blue-600" />
          <span className="text-sm font-medium text-blue-700">Fabric Data Warehouse</span>
          <span className="text-xs text-blue-500">(Destination)</span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* SOURCE: Fabric Lakehouse */}
        <div className="bg-white rounded-xl shadow-sm border-2 border-emerald-200 p-5">
          <h3 className="text-base font-semibold text-gray-900 mb-1 flex items-center gap-2">
            <FolderOpen className="w-5 h-5 text-emerald-600" />
            Source — Fabric Lakehouse
          </h3>
          <p className="text-xs text-gray-500 mb-4">Where the JSON file lives in your Lakehouse</p>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Lakehouse Name</label>
              <input
                type="text"
                value={destination.lakehouse_name}
                onChange={(e) => update('lakehouse_name', e.target.value)}
                placeholder="lk_Genesys"
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              />
              <p className="text-xs text-gray-400 mt-1">
                Name of the Fabric Lakehouse (e.g. <code className="bg-gray-100 px-1 rounded">lk_Genesys</code>). Required for the notebook to read files.
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">JSON File Path</label>
              <input
                type="text"
                value={destination.source_path}
                onChange={(e) => update('source_path', e.target.value)}
                placeholder="Files/raw/data.json"
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              />
              <p className="text-xs text-gray-400 mt-1">
                Relative Lakehouse path (e.g. <code className="bg-gray-100 px-1 rounded">Files/raw/patients.json</code>) or full ABFSS URL
              </p>
            </div>

            <div className="flex gap-4">
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={destination.multiline}
                  onChange={(e) => update('multiline', e.target.checked)}
                  className="rounded border-gray-300 text-emerald-600 focus:ring-emerald-500"
                />
                Multiline JSON
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={destination.is_array}
                  onChange={(e) => update('is_array', e.target.checked)}
                  className="rounded border-gray-300 text-emerald-600 focus:ring-emerald-500"
                />
                Root is Array
              </label>
            </div>

            <div className="bg-emerald-50 border border-emerald-100 rounded-lg p-3">
              <p className="text-xs text-emerald-700"><FileJson className="w-3.5 h-3.5 inline mr-1" />
                The notebook reads JSON from the Lakehouse Files section using PySpark <code className="bg-emerald-100 px-1 rounded">spark.read.json()</code>
              </p>
            </div>
          </div>
        </div>

        {/* DESTINATION: Fabric Data Warehouse */}
        <div className="bg-white rounded-xl shadow-sm border-2 border-blue-200 p-5">
          <h3 className="text-base font-semibold text-gray-900 mb-1 flex items-center gap-2">
            <Warehouse className="w-5 h-5 text-blue-600" />
            Destination — Fabric Data Warehouse
          </h3>
          <p className="text-xs text-gray-500 mb-4">Target table in your Warehouse (auto-created if missing)</p>

          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Schema</label>
                <input
                  type="text"
                  value={destination.target_schema}
                  onChange={(e) => update('target_schema', e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Table Name</label>
                <input
                  type="text"
                  value={destination.target_table}
                  onChange={(e) => update('target_table', e.target.value)}
                  placeholder="patient_encounters"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>

            {/* Table behavior info */}
            <div className="bg-blue-50 border border-blue-100 rounded-lg p-3 space-y-1.5">
              <p className="text-xs text-blue-700 flex items-center gap-1">
                <Plus className="w-3.5 h-3.5" />
                <strong>Table doesn't exist?</strong> — Auto-creates with CREATE TABLE using your selected columns
              </p>
              <p className="text-xs text-blue-700 flex items-center gap-1">
                <Columns3 className="w-3.5 h-3.5" />
                <strong>Table exists?</strong> — Detects new columns and runs ALTER TABLE ADD COLUMN for schema evolution
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Load Mode</label>
              <div className="space-y-2">
                {LOAD_MODES.map((mode) => (
                  <label
                    key={mode.value}
                    className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition ${
                      destination.load_mode === mode.value
                        ? 'border-blue-400 bg-blue-50 ring-1 ring-blue-300'
                        : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
                    }`}
                  >
                    <input
                      type="radio"
                      name="load_mode"
                      value={mode.value}
                      checked={destination.load_mode === mode.value}
                      onChange={() => update('load_mode', mode.value)}
                      className="mt-0.5 text-blue-600 focus:ring-blue-500"
                    />
                    <div>
                      <span className="text-sm font-medium text-gray-800">{mode.label}</span>
                      <p className="text-xs text-gray-500">{mode.desc}</p>
                    </div>
                  </label>
                ))}
              </div>
            </div>

            {/* Merge Keys */}
            {destination.load_mode === 'merge' && (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2 flex items-center gap-1">
                  <Key className="w-3.5 h-3.5" /> Merge Keys (match on these columns)
                </label>
                <div className="flex flex-wrap gap-2">
                  {selectedCols.map((col) => (
                    <button
                      key={col.id}
                      onClick={() => toggleMergeKey(col.alias)}
                      className={`px-3 py-1 rounded-full text-xs font-medium transition ${
                        destination.merge_keys.includes(col.alias)
                          ? 'bg-blue-100 text-blue-700 ring-1 ring-blue-300'
                          : 'bg-gray-100 text-gray-500 hover:bg-gray-200'
                      }`}
                    >
                      {col.alias}
                    </button>
                  ))}
                </div>
                {destination.merge_keys.length === 0 && (
                  <p className="text-xs text-amber-600 mt-1">Select at least one merge key for upsert</p>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Notebook Name + Schedule row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Notebook Name */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
          <h3 className="text-base font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <FileJson className="w-4 h-4 text-purple-600" /> Notebook Settings
          </h3>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Notebook Name</label>
            <input
              type="text"
              value={destination.notebook_name}
              onChange={(e) => update('notebook_name', e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
            />
            <p className="text-xs text-gray-400 mt-1">Name when deployed to Fabric workspace</p>
          </div>
        </div>

        {/* Schedule */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
          <h3 className="text-base font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Clock className="w-4 h-4 text-amber-600" /> Pipeline Schedule
          </h3>

          <label className="flex items-center gap-2 text-sm mb-4">
            <input
              type="checkbox"
              checked={schedule.enabled}
              onChange={(e) => setSchedule((s) => ({ ...s, enabled: e.target.checked }))}
              className="rounded border-gray-300 text-amber-600 focus:ring-amber-500"
            />
            Enable Scheduled Pipeline
          </label>

          {schedule.enabled && (
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Frequency</label>
                  <select
                    value={schedule.frequency}
                    onChange={(e) => setSchedule((s) => ({ ...s, frequency: e.target.value }))}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-amber-500"
                  >
                    {['Minute', 'Hour', 'Day', 'Week', 'Month'].map((f) => (
                      <option key={f} value={f}>{f}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Every</label>
                  <input
                    type="number"
                    min={1}
                    value={schedule.interval}
                    onChange={(e) => setSchedule((s) => ({ ...s, interval: parseInt(e.target.value) || 1 }))}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-amber-500"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">Start Time (UTC)</label>
                <input
                  type="datetime-local"
                  value={schedule.start_time}
                  onChange={(e) => setSchedule((s) => ({ ...s, start_time: e.target.value }))}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-amber-500"
                />
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Summary Card */}
      <div className="bg-gradient-to-r from-slate-50 to-blue-50 rounded-xl border border-gray-200 p-5">
        <h4 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
          <Table2 className="w-4 h-4" /> Pipeline Summary
        </h4>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
          <div className="bg-white rounded-lg p-3 border">
            <p className="text-gray-500 mb-0.5">Source</p>
            <p className="font-mono font-medium text-gray-800 truncate" title={destination.source_path}>
              {destination.source_path || '(not set)'}
            </p>
          </div>
          <div className="bg-white rounded-lg p-3 border">
            <p className="text-gray-500 mb-0.5">Destination Table</p>
            <p className="font-mono font-medium text-gray-800">
              {destination.target_schema}.{destination.target_table || '(not set)'}
            </p>
          </div>
          <div className="bg-white rounded-lg p-3 border">
            <p className="text-gray-500 mb-0.5">Load Mode</p>
            <p className="font-medium text-gray-800 capitalize">{destination.load_mode}</p>
            {destination.load_mode === 'merge' && (
              <p className="text-gray-400 mt-0.5">Keys: {destination.merge_keys.join(', ') || '(none)'}</p>
            )}
          </div>
          <div className="bg-white rounded-lg p-3 border">
            <p className="text-gray-500 mb-0.5">Columns / Schedule</p>
            <p className="font-medium text-gray-800">
              {selectedCols.length} columns
              {schedule.enabled ? ` • Every ${schedule.interval} ${schedule.frequency}` : ' • Manual'}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
