import React, { useState, useEffect } from 'react';
import { Code, RefreshCw, Loader2, Copy, Check } from 'lucide-react';
import { previewCode } from '../services/api';

export default function NotebookPreview({ config, onCellsLoaded, externalCells }) {
  const [cells, setCells] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [copied, setCopied] = useState(null);

  // Sync with externally-updated cells (e.g. after AI healing)
  useEffect(() => {
    if (externalCells && externalCells.length > 0) {
      setCells(externalCells);
    }
  }, [externalCells]);

  const loadPreview = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await previewCode(config);
      const loadedCells = data.cells || [];
      setCells(loadedCells);
      if (onCellsLoaded) onCellsLoaded(loadedCells);
    } catch (err) {
      setError(err.response?.data?.error || err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (config.selected_columns?.length > 0) {
      loadPreview();
    }
  }, []); // Load once on mount

  const copyCell = (code, index) => {
    navigator.clipboard.writeText(code);
    setCopied(index);
    setTimeout(() => setCopied(null), 2000);
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200">
      <div className="p-4 border-b border-gray-100 flex items-center justify-between">
        <div>
          <h2 className="text-base font-semibold text-gray-900 flex items-center gap-2">
            <Code className="w-4 h-4 text-blue-600" /> PySpark Notebook Preview
          </h2>
          <p className="text-xs text-gray-500">{cells.length} cells</p>
        </div>
        <button
          onClick={loadPreview}
          disabled={loading}
          className="flex items-center gap-1.5 text-sm text-blue-600 hover:text-blue-800 disabled:opacity-50"
        >
          {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
          Refresh
        </button>
      </div>

      <div className="p-4 space-y-4 max-h-[600px] overflow-auto">
        {error && (
          <div className="text-sm text-red-600 bg-red-50 p-3 rounded-lg">{error}</div>
        )}

        {loading && cells.length === 0 && (
          <div className="flex items-center justify-center py-12 text-gray-400">
            <Loader2 className="w-6 h-6 animate-spin" />
          </div>
        )}

        {cells.map((cell, i) => {
          const isHealed = cell.healed;
          return (
          <div key={i} className={`rounded-lg overflow-hidden border ${
            isHealed ? 'border-blue-300 ring-1 ring-blue-200' : 'border-gray-200'
          }`}>
            <div className={`px-3 py-1.5 flex items-center justify-between ${
              isHealed ? 'bg-blue-50' : 'bg-gray-100'
            }`}>
              <span className="text-xs font-medium text-gray-600 flex items-center gap-1.5">
                [{i + 1}] {cell.title}
                {isHealed && (
                  <span className="text-[9px] px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded-full font-semibold">
                    HEALED
                  </span>
                )}
              </span>
              <button
                onClick={() => copyCell(cell.code, i)}
                className="text-gray-400 hover:text-gray-600 p-1"
                title="Copy cell"
              >
                {copied === i ? <Check className="w-3.5 h-3.5 text-green-500" /> : <Copy className="w-3.5 h-3.5" />}
              </button>
            </div>
            <pre className="code-block text-xs leading-5 overflow-x-auto">
              <code>{cell.code}</code>
            </pre>
          </div>
          );
        })}
      </div>
    </div>
  );
}
