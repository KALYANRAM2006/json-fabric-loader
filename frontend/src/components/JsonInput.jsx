import React, { useState, useCallback } from 'react';
import { Upload, FileJson, Clipboard, Loader2, AlertCircle, Brain } from 'lucide-react';
import { parseJson, parseJsonFile } from '../services/api';
import AILakehouseScanner from './AILakehouseScanner';

export default function JsonInput({ onParsed, rawJson, setRawJson }) {
  const [mode, setMode] = useState('paste'); // paste | upload | ai-scan
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleParse = useCallback(async () => {
    if (!rawJson.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await parseJson(rawJson);
      onParsed(data);
    } catch (err) {
      setError(err.response?.data?.error || err.message || 'Failed to parse JSON');
    } finally {
      setLoading(false);
    }
  }, [rawJson, onParsed]);

  const handleFileUpload = useCallback(async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const data = await parseJsonFile(file);
      // Also set rawJson for reference
      const reader = new FileReader();
      reader.onload = (ev) => setRawJson(ev.target.result);
      reader.readAsText(file.slice(0, 500000)); // first 500KB for display
      onParsed(data);
    } catch (err) {
      setError(err.response?.data?.error || err.message || 'Failed to parse file');
    } finally {
      setLoading(false);
    }
  }, [onParsed, setRawJson]);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file && file.name.endsWith('.json')) {
      handleFileUpload({ target: { files: [file] } });
    }
  }, [handleFileUpload]);

  const loadSample = () => {
    const sample = JSON.stringify({
      "patients": [
        {
          "pat_id": "Z1234567",
          "pat_name": "DOE, JOHN",
          "birth_date": "1985-03-15",
          "sex": "Male",
          "address": {
            "street": "123 Main St",
            "city": "Los Angeles",
            "state": "CA",
            "zip": "90048"
          },
          "encounters": [
            {
              "enc_id": "E999001",
              "visit_type": "Office Visit",
              "contact_date": "2025-01-15",
              "department": "Internal Medicine",
              "diagnoses": [
                { "dx_code": "E11.9", "dx_name": "Type 2 Diabetes" }
              ]
            }
          ]
        }
      ]
    }, null, 2);
    setRawJson(sample);
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200">
      <div className="p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-1">Provide JSON Data</h2>
        <p className="text-sm text-gray-500 mb-4">Paste JSON or upload a .json file. We'll detect the schema automatically.</p>

        {/* Mode Tabs */}
        <div className="flex gap-2 mb-4">
          <button
            onClick={() => setMode('paste')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition ${
              mode === 'paste' ? 'bg-blue-50 text-blue-700 ring-1 ring-blue-200' : 'text-gray-500 hover:bg-gray-50'
            }`}
          >
            <Clipboard className="w-4 h-4" /> Paste JSON
          </button>
          <button
            onClick={() => setMode('upload')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition ${
              mode === 'upload' ? 'bg-blue-50 text-blue-700 ring-1 ring-blue-200' : 'text-gray-500 hover:bg-gray-50'
            }`}
          >
            <Upload className="w-4 h-4" /> Upload File
          </button>
          <button
            onClick={() => setMode('ai-scan')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition ${
              mode === 'ai-scan' ? 'bg-gradient-to-r from-purple-50 to-blue-50 text-purple-700 ring-1 ring-purple-200' : 'text-gray-500 hover:bg-gray-50'
            }`}
          >
            <Brain className="w-4 h-4" /> AI Scan Lakehouse
          </button>
        </div>

        {mode === 'paste' && (
          <>
            <div className="relative">
              <textarea
                value={rawJson}
                onChange={(e) => setRawJson(e.target.value)}
                placeholder='{"key": "value", ...}'
                rows={16}
                className="w-full font-mono text-sm border border-gray-300 rounded-lg p-4 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-y bg-gray-50"
                spellCheck={false}
              />
              {!rawJson && (
                <button
                  onClick={loadSample}
                  className="absolute top-3 right-3 text-xs text-blue-600 hover:text-blue-800 bg-white px-2 py-1 rounded border border-blue-200"
                >
                  Load Sample
                </button>
              )}
            </div>
            <div className="flex items-center justify-between mt-3">
              <span className="text-xs text-gray-400">
                {rawJson ? `${rawJson.length.toLocaleString()} chars` : 'No data'}
              </span>
              <button
                onClick={handleParse}
                disabled={!rawJson.trim() || loading}
                className="px-5 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileJson className="w-4 h-4" />}
                Parse JSON
              </button>
            </div>
          </>
        )}

        {mode === 'upload' && (
          <div
            onDrop={handleDrop}
            onDragOver={(e) => e.preventDefault()}
            className="border-2 border-dashed border-gray-300 rounded-lg p-12 text-center hover:border-blue-400 transition"
          >
            <Upload className="w-10 h-10 text-gray-400 mx-auto mb-3" />
            <p className="text-sm text-gray-600 mb-2">Drag & drop a .json file here, or click to browse</p>
            <input
              type="file"
              accept=".json"
              onChange={handleFileUpload}
              className="hidden"
              id="json-upload"
            />
            <label
              htmlFor="json-upload"
              className="inline-block px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 cursor-pointer"
            >
              Choose File
            </label>
            {loading && (
              <div className="mt-4 flex items-center justify-center gap-2 text-blue-600">
                <Loader2 className="w-4 h-4 animate-spin" /> Parsing...
              </div>
            )}
          </div>
        )}

        {/* AI Scan Mode */}
        {mode === 'ai-scan' && (
          <div className="mt-4">
            <AILakehouseScanner onParsed={onParsed} />
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="mt-3 flex items-start gap-2 text-red-600 bg-red-50 border border-red-200 rounded-lg p-3 text-sm">
            <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>
    </div>
  );
}
