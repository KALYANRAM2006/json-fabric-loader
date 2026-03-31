import React, { useState, useRef, useCallback } from 'react';
import { ArrowRight, Trash2, GripVertical, ArrowUp, ArrowDown, MoveVertical } from 'lucide-react';

const SPARK_TYPES = [
  'StringType', 'IntegerType', 'LongType', 'DoubleType',
  'BooleanType', 'DateType', 'TimestampType', 'DecimalType',
];

export default function ColumnMapper({ columnConfig, setColumnConfig }) {
  const selected = columnConfig.filter((c) => c.selected);
  const [dragIdx, setDragIdx] = useState(null);
  const [overIdx, setOverIdx] = useState(null);
  const dragRef = useRef(null);

  // --- helpers to work on the "selected" sub-array but persist order in the full array ---

  // Get indices of selected items in columnConfig
  const selectedIndices = columnConfig
    .map((c, i) => (c.selected ? i : -1))
    .filter((i) => i !== -1);

  const updateColumn = (id, field, value) => {
    setColumnConfig((prev) =>
      prev.map((c) => (c.id === id ? { ...c, [field]: value } : c))
    );
  };

  const removeColumn = (id) => {
    setColumnConfig((prev) =>
      prev.map((c) => (c.id === id ? { ...c, selected: false } : c))
    );
  };

  // Move a selected row from position `from` to position `to` (within the selected sub-list)
  const moveRow = useCallback(
    (from, to) => {
      if (from === to) return;
      setColumnConfig((prev) => {
        const arr = [...prev];
        // Extract the full-array indices of the selected items
        const selIdxs = arr.map((c, i) => (c.selected ? i : -1)).filter((i) => i !== -1);
        // Reorder the selected indices
        const moved = selIdxs.splice(from, 1)[0];
        selIdxs.splice(to, 0, moved);
        // Pull the selected items out in the new order
        const selectedItems = selIdxs.map((i) => arr[i]);
        // Rebuild: keep non-selected in place, fill selected slots with reordered items
        let s = 0;
        return arr.map((c) => {
          if (c.selected) return selectedItems[s++];
          return c;
        });
      });
    },
    [setColumnConfig]
  );

  // --- Drag & drop handlers ---
  const handleDragStart = (e, idx) => {
    setDragIdx(idx);
    dragRef.current = idx;
    e.dataTransfer.effectAllowed = 'move';
    // Make the drag image semi-transparent
    if (e.currentTarget) {
      e.dataTransfer.setDragImage(e.currentTarget, 0, 0);
    }
  };

  const handleDragOver = (e, idx) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    setOverIdx(idx);
  };

  const handleDrop = (e, toIdx) => {
    e.preventDefault();
    const fromIdx = dragRef.current;
    if (fromIdx !== null && fromIdx !== toIdx) {
      moveRow(fromIdx, toIdx);
    }
    setDragIdx(null);
    setOverIdx(null);
    dragRef.current = null;
  };

  const handleDragEnd = () => {
    setDragIdx(null);
    setOverIdx(null);
    dragRef.current = null;
  };

  if (selected.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center text-gray-500">
        No columns selected. Go back to select columns.
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200">
      <div className="p-4 border-b border-gray-100">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">Column Mapping & Order</h2>
            <p className="text-xs text-gray-500">
              {selected.length} columns — drag <GripVertical className="w-3 h-3 inline" /> to reorder, rename aliases, override types
            </p>
          </div>
          <div className="flex items-center gap-1 text-xs text-gray-400">
            <MoveVertical className="w-3.5 h-3.5" />
            <span>Column order = CREATE TABLE order</span>
          </div>
        </div>
      </div>
      <div className="overflow-auto max-h-[500px]">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 sticky top-0 z-10">
            <tr>
              <th className="w-6 px-1 py-2"></th>
              <th className="w-10 px-1 py-2 text-center text-xs font-medium text-gray-500">#</th>
              <th className="text-left px-3 py-2 font-medium text-gray-600">JSON Path</th>
              <th className="text-center px-2 py-2 w-8"></th>
              <th className="text-left px-3 py-2 font-medium text-gray-600">Alias (Column Name)</th>
              <th className="text-left px-3 py-2 font-medium text-gray-600">Spark Type</th>
              <th className="text-left px-3 py-2 font-medium text-gray-600">Fabric Type</th>
              <th className="text-left px-3 py-2 font-medium text-gray-600">Sample</th>
              <th className="w-20 px-2 py-2 text-center font-medium text-gray-600">Move</th>
              <th className="px-2 py-2 w-8"></th>
            </tr>
          </thead>
          <tbody>
            {selected.map((col, idx) => {
              const isDragging = dragIdx === idx;
              const isOver = overIdx === idx && dragIdx !== idx;
              return (
                <tr
                  key={col.id}
                  draggable
                  onDragStart={(e) => handleDragStart(e, idx)}
                  onDragOver={(e) => handleDragOver(e, idx)}
                  onDrop={(e) => handleDrop(e, idx)}
                  onDragEnd={handleDragEnd}
                  className={`border-t border-gray-100 transition-colors
                    ${isDragging ? 'opacity-40 bg-blue-50' : 'hover:bg-blue-50/30'}
                    ${isOver ? 'border-t-2 border-t-blue-500' : ''}
                  `}
                >
                  {/* Drag handle */}
                  <td className="px-1 py-2 cursor-grab active:cursor-grabbing">
                    <GripVertical className="w-4 h-4 text-gray-300 hover:text-gray-500" />
                  </td>
                  {/* Row number */}
                  <td className="px-1 py-2 text-center">
                    <span className="text-xs font-mono text-gray-400 bg-gray-100 rounded px-1.5 py-0.5">
                      {idx + 1}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-mono text-xs text-gray-600">{col.path}</td>
                  <td className="px-2 py-2 text-center"><ArrowRight className="w-3.5 h-3.5 text-gray-400" /></td>
                  <td className="px-3 py-2">
                    <input
                      type="text"
                      value={col.alias}
                      onChange={(e) => updateColumn(col.id, 'alias', e.target.value)}
                      className="w-full border border-gray-200 rounded px-2 py-1 text-sm focus:ring-1 focus:ring-blue-500 font-mono"
                    />
                  </td>
                  <td className="px-3 py-2">
                    <select
                      value={col.spark_type}
                      onChange={(e) => updateColumn(col.id, 'spark_type', e.target.value)}
                      className="w-full border border-gray-200 rounded px-2 py-1 text-sm focus:ring-1 focus:ring-blue-500"
                    >
                      {SPARK_TYPES.map((t) => (
                        <option key={t} value={t}>{t}</option>
                      ))}
                    </select>
                  </td>
                  <td className="px-3 py-2 text-xs text-gray-500 font-mono">{col.fabric_type}</td>
                  <td className="px-3 py-2 text-xs text-gray-400 truncate max-w-[130px]" title={String(col.sample_value ?? '')}>
                    {col.sample_value !== null && col.sample_value !== undefined ? String(col.sample_value) : '—'}
                  </td>
                  {/* Arrow buttons */}
                  <td className="px-2 py-2 text-center">
                    <div className="flex items-center justify-center gap-0.5">
                      <button
                        onClick={() => moveRow(idx, Math.max(0, idx - 1))}
                        disabled={idx === 0}
                        className="p-0.5 text-gray-400 hover:text-blue-600 disabled:opacity-20 disabled:cursor-not-allowed"
                        title="Move up"
                      >
                        <ArrowUp className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => moveRow(idx, Math.min(selected.length - 1, idx + 1))}
                        disabled={idx === selected.length - 1}
                        className="p-0.5 text-gray-400 hover:text-blue-600 disabled:opacity-20 disabled:cursor-not-allowed"
                        title="Move down"
                      >
                        <ArrowDown className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                  <td className="px-2 py-2">
                    <button onClick={() => removeColumn(col.id)} className="p-1 text-gray-400 hover:text-red-500">
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="px-4 py-2 border-t border-gray-100 bg-gray-50/50 text-xs text-gray-400 flex items-center gap-1">
        <MoveVertical className="w-3 h-3" />
        The column order here determines the column order in the CREATE TABLE statement and the Fabric warehouse table.
      </div>
    </div>
  );
}
