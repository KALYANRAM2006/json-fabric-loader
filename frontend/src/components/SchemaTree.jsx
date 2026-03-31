import React, { useMemo, useState, useCallback } from 'react';
import {
  ChevronRight, ChevronDown, Braces, List, Type, Hash,
  Calendar, ToggleLeft, FileJson, Database, Search, X,
  Filter, ListTree, TableProperties, Plus
} from 'lucide-react';

const TYPE_ICONS = {
  object: Braces,
  array: List,
  string: Type,
  integer: Hash,
  long: Hash,
  float: Hash,
  boolean: ToggleLeft,
  date: Calendar,
  timestamp: Calendar,
};

const TYPE_COLORS = {
  object: 'text-purple-500',
  array: 'text-orange-500',
  string: 'text-green-600',
  integer: 'text-blue-600',
  long: 'text-blue-600',
  float: 'text-cyan-600',
  boolean: 'text-amber-600',
  date: 'text-pink-600',
  timestamp: 'text-pink-600',
};

// Highlight search matches in node names
function highlightText(text, query) {
  if (!query) return text;
  const idx = text.toLowerCase().indexOf(query.toLowerCase());
  if (idx === -1) return text;
  return (
    <>
      {text.slice(0, idx)}
      <mark className="bg-yellow-200 text-yellow-900 rounded px-0.5">{text.slice(idx, idx + query.length)}</mark>
      {text.slice(idx + query.length)}
    </>
  );
}

// Check if a node or any descendant matches a search query + type filters
function nodeMatches(node, query, typeFilters) {
  const q = query.toLowerCase();
  const nameMatch = !q || node.name.toLowerCase().includes(q) || node.path.toLowerCase().includes(q);
  const typeMatch = typeFilters.length === 0 || typeFilters.includes(node.type);
  const selfMatch = nameMatch && typeMatch;

  if (selfMatch) return true;

  // Check children recursively
  if (node.children && node.children.length > 0) {
    return node.children.some((child) => nodeMatches(child, query, typeFilters));
  }
  return false;
}

// Filter schema tree, keeping parent nodes that have matching descendants
function filterTree(nodes, query, typeFilters) {
  if (!query && typeFilters.length === 0) return nodes;
  return nodes
    .filter((node) => node.isSeparator || nodeMatches(node, query, typeFilters))
    .map((node) => {
      if (node.children && node.children.length > 0) {
        return { ...node, children: filterTree(node.children, query, typeFilters) };
      }
      return node;
    });
}

// Flatten tree into leaf-only list for flat view
function flattenLeaves(nodes, parentPath = '') {
  const result = [];
  nodes.forEach((node) => {
    // Skip separator nodes
    if (node.isSeparator) return;

    if (node.children && node.children.length > 0) {
      result.push(...flattenLeaves(node.children, node.path));
    } else {
      result.push({ ...node, parentPath });
    }
  });
  return result;
}

function TreeNode({ node, columnConfig, setColumnConfig, expanded, toggleExpand, depth = 0, highlight = '', onAddChild }) {
  // Handle separator nodes
  if (node.isSeparator) {
    return (
      <div className="px-3 py-2 text-xs font-semibold text-purple-600 bg-purple-50 border-t-2 border-purple-200 mt-2">
        {node.name}
      </div>
    );
  }

  const isLeaf = !node.children || node.children.length === 0;
  const isExpanded = expanded[node.id];
  const configItem = columnConfig.find((c) => c.id === node.id);
  const isSelected = configItem?.selected ?? false;

  const Icon = TYPE_ICONS[node.type] || FileJson;
  const color = TYPE_COLORS[node.type] || 'text-gray-500';

  const toggleSelect = () => {
    if (!isLeaf) {
      // Toggle all children
      const leafIds = [];
      const collectLeaves = (n) => {
        if (!n.children || n.children.length === 0) {
          leafIds.push(n.id);
        } else {
          n.children.forEach(collectLeaves);
        }
      };
      collectLeaves(node);

      const allSelected = leafIds.every((id) => columnConfig.find((c) => c.id === id)?.selected);
      setColumnConfig((prev) =>
        prev.map((c) => (leafIds.includes(c.id) ? { ...c, selected: !allSelected } : c))
      );
    } else {
      setColumnConfig((prev) =>
        prev.map((c) => (c.id === node.id ? { ...c, selected: !c.selected } : c))
      );
    }
  };

  // For parent nodes, compute partial/full check state
  const childLeafIds = useMemo(() => {
    if (isLeaf) return [];
    const ids = [];
    const collect = (n) => {
      if (!n.children || n.children.length === 0) ids.push(n.id);
      else n.children.forEach(collect);
    };
    collect(node);
    return ids;
  }, [node, isLeaf]);

  const allChildrenSelected = !isLeaf && childLeafIds.every((id) => columnConfig.find((c) => c.id === id)?.selected);
  const someChildrenSelected = !isLeaf && !allChildrenSelected && childLeafIds.some((id) => columnConfig.find((c) => c.id === id)?.selected);

  return (
    <div>
      <div
        className={`flex items-center gap-1.5 py-1 px-2 rounded hover:bg-blue-50 group cursor-pointer`}
        style={{ paddingLeft: `${depth * 20 + 8}px` }}
      >
        {/* Expand/collapse */}
        {!isLeaf ? (
          <button onClick={() => toggleExpand(node.id)} className="p-0.5 hover:bg-gray-200 rounded">
            {isExpanded ? <ChevronDown className="w-3.5 h-3.5 text-gray-500" /> : <ChevronRight className="w-3.5 h-3.5 text-gray-500" />}
          </button>
        ) : (
          <span className="w-4.5" />
        )}

        {/* Checkbox */}
        <input
          type="checkbox"
          checked={isLeaf ? isSelected : allChildrenSelected}
          ref={(el) => {
            if (el) el.indeterminate = someChildrenSelected;
          }}
          onChange={toggleSelect}
          className="tree-node-checkbox flex-shrink-0"
        />

        {/* Icon */}
        <Icon className={`w-4 h-4 flex-shrink-0 ${color}`} />

        {/* Name */}
        <span
          className={`text-sm font-medium ${isLeaf ? 'text-gray-800' : 'text-gray-600'}`}
          onClick={() => !isLeaf && toggleExpand(node.id)}
        >
          {highlight ? highlightText(node.name, highlight) : node.name}
        </span>

        {/* Type badge */}
        <span className={`text-xs px-1.5 py-0.5 rounded-full font-mono ${color} bg-gray-100`}>
          {node.spark_type || node.type}
        </span>

        {/* Custom field badge */}
        {configItem?.custom && (
          <span className="text-xs px-1.5 py-0.5 rounded-full bg-purple-100 text-purple-700 font-medium">
            Custom
          </span>
        )}

        {/* Add child field button (for objects and arrays) */}
        {(node.type === 'object' || node.type === 'array') && (
          <button
            onClick={(e) => {
              e.stopPropagation();
              onAddChild?.(node);
            }}
            className="ml-auto p-1 text-purple-500 hover:bg-purple-100 rounded opacity-0 group-hover:opacity-100 transition"
            title="Add field here"
          >
            <Plus className="w-3.5 h-3.5" />
          </button>
        )}

        {/* Sample value */}
        {isLeaf && node.sample_value !== null && node.sample_value !== undefined && (
          <span className="text-xs text-gray-400 ml-auto truncate max-w-[200px]" title={String(node.sample_value)}>
            = {String(node.sample_value)}
          </span>
        )}

        {/* Array indicator */}
        {node.is_array && (
          <span className="text-xs text-orange-500 bg-orange-50 px-1.5 rounded-full">[]</span>
        )}
      </div>

      {/* Children */}
      {!isLeaf && isExpanded && (
        <div>
          {node.children.map((child) => (
            <TreeNode
              key={child.id}
              node={child}
              columnConfig={columnConfig}
              setColumnConfig={setColumnConfig}
              expanded={expanded}
              toggleExpand={toggleExpand}
              depth={depth + 1}
              highlight={highlight}
              onAddChild={onAddChild}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default function SchemaTree({ schema, sampleData, stats, columnConfig, setColumnConfig }) {
  const [customFields, setCustomFields] = useState([]); // Track custom fields separately

  const [expanded, setExpanded] = useState(() => {
    const exp = {};
    const walk = (nodes, depth = 0) => {
      nodes.forEach((n) => {
        if (n.children && n.children.length > 0 && depth < 2) {
          exp[n.id] = true;
          walk(n.children, depth + 1);
        }
      });
    };
    if (schema) walk(schema);
    return exp;
  });

  const [searchQuery, setSearchQuery] = useState('');
  const [typeFilters, setTypeFilters] = useState([]);
  const [viewMode, setViewMode] = useState('tree'); // tree | flat
  const [showAddField, setShowAddField] = useState(false);
  const [addFieldParent, setAddFieldParent] = useState(null); // Parent node where field will be added
  const [newField, setNewField] = useState({ name: '', type: 'string' });

  // Merge original schema with custom fields for display
  const mergedSchema = useMemo(() => {
    console.log('=== MERGE SCHEMA DEBUG ===');
    console.log('Schema length:', schema?.length || 0);
    console.log('Custom fields:', customFields);
    console.log('Custom fields length:', customFields.length);

    if (!schema && customFields.length === 0) return [];
    if (!schema) return customFields;
    if (customFields.length === 0) return schema;

    // Function to insert custom fields into the tree at their parent locations
    const insertCustomFields = (nodes) => {
      return nodes.map(node => {
        // Find custom fields that belong to this node as children
        const childCustomFields = customFields.filter(cf => {
          const matches = cf.parentId === node.id;
          if (matches) {
            console.log(`✓ Custom field "${cf.name}" (id: ${cf.id}) matched to parent "${node.name}" (id: ${node.id})`);
          }
          return matches;
        });

        let updatedChildren = node.children ? [...node.children] : [];

        // Add custom children
        if (childCustomFields.length > 0) {
          console.log(`Inserting ${childCustomFields.length} custom fields into "${node.name}":`, childCustomFields.map(cf => cf.name));
          updatedChildren = [...updatedChildren, ...childCustomFields];
        }

        // Recursively process children
        if (updatedChildren.length > 0) {
          updatedChildren = insertCustomFields(updatedChildren);
        }

        return {
          ...node,
          children: updatedChildren
        };
      });
    };

    // Start with original schema
    let merged = insertCustomFields(schema);

    // Add root-level custom fields (those without a parent)
    const rootCustomFields = customFields.filter(cf => !cf.parentId);
    if (rootCustomFields.length > 0) {
      console.log('Adding root-level custom fields:', rootCustomFields.map(cf => cf.name));
      const customSection = [
        {
          id: 'custom_section_separator',
          name: `─── Custom Fields (${rootCustomFields.length}) ───`,
          type: 'separator',
          path: '',
          sample_value: null,
          children: [],
          isSeparator: true
        },
        ...rootCustomFields
      ];
      merged = [...merged, ...customSection];
    }

    console.log('Final merged schema length:', merged.length);
    console.log('=== END MERGE DEBUG ===');
    return merged;
  }, [schema, customFields]);

  const toggleExpand = (id) => setExpanded((prev) => ({ ...prev, [id]: !prev[id] }));

  const selectedCount = columnConfig.filter((c) => c.selected).length;
  const totalCount = columnConfig.length;

  // Filtered schema based on search + type filters
  const filteredSchema = useMemo(() => {
    if (!mergedSchema || mergedSchema.length === 0) return [];
    return filterTree(mergedSchema, searchQuery, typeFilters);
  }, [mergedSchema, searchQuery, typeFilters]);

  // Flat leaf list for flat view mode
  const flatLeaves = useMemo(() => {
    if (!mergedSchema || mergedSchema.length === 0) return [];
    const leaves = flattenLeaves(filteredSchema);
    return leaves;
  }, [filteredSchema, mergedSchema]);

  // Auto-expand all when searching
  const expandForSearch = useCallback(() => {
    if (!mergedSchema || mergedSchema.length === 0) return;
    const exp = {};
    const walk = (nodes) => {
      nodes.forEach((n) => {
        if (n.children && n.children.length > 0) {
          exp[n.id] = true;
          walk(n.children);
        }
      });
    };
    walk(mergedSchema);
    setExpanded(exp);
  }, [mergedSchema]);

  const expandAll = () => {
    if (!mergedSchema || mergedSchema.length === 0) return;
    const exp = {};
    const walk = (nodes) => {
      nodes.forEach((n) => {
        if (n.children && n.children.length > 0) {
          exp[n.id] = true;
          walk(n.children);
        }
      });
    };
    walk(mergedSchema);
    setExpanded(exp);
  };

  const collapseAll = () => setExpanded({});

  const selectAll = () => setColumnConfig((prev) => prev.map((c) => ({ ...c, selected: true })));
  const selectNone = () => setColumnConfig((prev) => prev.map((c) => ({ ...c, selected: false })));

  // Select only filtered/visible leaves
  const selectFiltered = () => {
    const visibleIds = new Set(flatLeaves.map((l) => l.id));
    setColumnConfig((prev) =>
      prev.map((c) => (visibleIds.has(c.id) ? { ...c, selected: true } : c))
    );
  };

  const toggleTypeFilter = (type) => {
    setTypeFilters((prev) =>
      prev.includes(type) ? prev.filter((t) => t !== type) : [...prev, type]
    );
  };

  const handleAddCustomField = () => {
    if (!newField.name) {
      alert('Please provide a field name');
      return;
    }

    // Construct the full path based on parent
    let fullPath;
    if (addFieldParent) {
      // Add as child of selected parent
      const parentPath = addFieldParent.path;
      // If parent has array notation, add field after it
      if (parentPath.includes('[*]')) {
        fullPath = `${parentPath}.${newField.name}`;
      } else {
        fullPath = parentPath ? `${parentPath}.${newField.name}` : newField.name;
      }
    } else {
      // Add at root level
      fullPath = newField.name;
    }

    // Create new field node
    const newId = `custom_${Date.now()}`;
    const newNode = {
      id: newId,
      name: newField.name,
      path: fullPath,
      type: newField.type,
      sample_value: null,
      children: [],
      spark_type: newField.type.toUpperCase(),
      parentId: addFieldParent?.id || null
    };

    // Always just add to customFields array - the merge logic will handle placement
    console.log('=== ADDING CUSTOM FIELD ===');
    console.log('New node:', newNode);
    console.log('Parent node:', addFieldParent);
    console.log('Parent ID:', addFieldParent?.id);
    console.log('Parent path:', addFieldParent?.path);

    setCustomFields((prev) => {
      const updated = [...prev, newNode];
      console.log('Previous customFields:', prev);
      console.log('Updated customFields:', updated);
      console.log('=== END ADDING CUSTOM FIELD ===');
      return updated;
    });

    // Add to columnConfig (selected by default)
    setColumnConfig((prev) => [
      ...prev,
      {
        id: newId,
        name: newField.name,
        path: fullPath,
        type: newField.type,
        selected: true,
        custom: true // Mark as manually added
      }
    ]);

    // Auto-expand the parent node to show the new field
    if (addFieldParent) {
      setExpanded(prev => ({ ...prev, [addFieldParent.id]: true }));
    }

    // Reset form and close modal
    setNewField({ name: '', type: 'string' });
    setAddFieldParent(null);
    setShowAddField(false);

    // Show success message
    setTimeout(() => {
      console.log(`✅ Custom field "${newNode.name}" added successfully! Check the tree for the new field.`);
      alert(`✅ Custom field "${newNode.name}" added successfully!\n\nPath: ${fullPath}\nType: ${newField.type.toUpperCase()}\n\n${addFieldParent ? `Added under: ${addFieldParent.name}` : 'Added at root level'}\n\nCheck browser console (F12) for detailed logs.`);
    }, 100);
  };

  const handleAddChildField = (parentNode) => {
    console.log('=== HANDLE ADD CHILD FIELD ===');
    console.log('Parent node clicked:', parentNode);
    console.log('Parent node id:', parentNode?.id);
    console.log('Parent node name:', parentNode?.name);
    console.log('Parent node path:', parentNode?.path);
    console.log('=== END HANDLE ADD CHILD FIELD ===');
    setAddFieldParent(parentNode);
    setShowAddField(true);
  };

  const ALL_TYPES = ['string', 'integer', 'long', 'float', 'boolean', 'date', 'timestamp', 'object', 'array'];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Schema Tree */}
      <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-gray-200">
        {/* Header */}
        <div className="p-4 border-b border-gray-100">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-lg font-semibold text-gray-900">Schema Tree</h2>
              <p className="text-xs text-gray-500">{selectedCount} of {totalCount} columns selected
                {searchQuery && ` • ${flatLeaves.length} matches`}
              </p>
            </div>
            <div className="flex gap-1.5">
              {/* View mode toggle */}
              <button
                onClick={() => setViewMode('tree')}
                className={`p-1.5 rounded ${viewMode === 'tree' ? 'bg-blue-100 text-blue-600' : 'text-gray-400 hover:text-gray-600'}`}
                title="Tree View"
              >
                <ListTree className="w-4 h-4" />
              </button>
              <button
                onClick={() => setViewMode('flat')}
                className={`p-1.5 rounded ${viewMode === 'flat' ? 'bg-blue-100 text-blue-600' : 'text-gray-400 hover:text-gray-600'}`}
                title="Flat List View"
              >
                <TableProperties className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Search Bar */}
          <div className="relative mb-3">
            <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                if (e.target.value && viewMode === 'tree') expandForSearch();
              }}
              placeholder="Search fields by name or path... (e.g. patient, address.city, enc_id)"
              className="w-full pl-9 pr-8 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute right-2 top-1/2 -translate-y-1/2 p-0.5 text-gray-400 hover:text-gray-600"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          {/* Type Filters */}
          <div className="flex items-center gap-1.5 flex-wrap mb-3">
            <Filter className="w-3.5 h-3.5 text-gray-400" />
            <span className="text-xs text-gray-500 mr-1">Type:</span>
            {ALL_TYPES.map((type) => {
              const color = TYPE_COLORS[type] || 'text-gray-500';
              const active = typeFilters.includes(type);
              return (
                <button
                  key={type}
                  onClick={() => toggleTypeFilter(type)}
                  className={`px-2 py-0.5 rounded-full text-xs font-medium transition ${
                    active
                      ? `${color} bg-gray-100 ring-1 ring-current`
                      : 'text-gray-400 bg-gray-50 hover:bg-gray-100'
                  }`}
                >
                  {type}
                </button>
              );
            })}
            {typeFilters.length > 0 && (
              <button
                onClick={() => setTypeFilters([])}
                className="text-xs text-red-500 hover:underline ml-1"
              >
                Clear
              </button>
            )}
          </div>

          {/* Actions */}
          <div className="flex items-center justify-between gap-2 text-xs">
            <div className="flex gap-2">
              <button onClick={expandAll} className="text-blue-600 hover:underline">Expand All</button>
              <span className="text-gray-300">|</span>
              <button onClick={collapseAll} className="text-blue-600 hover:underline">Collapse All</button>
              <span className="text-gray-300">|</span>
              <button onClick={selectAll} className="text-green-600 hover:underline">Select All</button>
              <span className="text-gray-300">|</span>
              <button onClick={selectNone} className="text-red-600 hover:underline">Select None</button>
              {searchQuery && (
                <>
                  <span className="text-gray-300">|</span>
                  <button onClick={selectFiltered} className="text-purple-600 hover:underline">Select Matches</button>
                </>
              )}
            </div>
            <button
              onClick={() => setShowAddField(true)}
              className="flex items-center gap-1 px-2 py-1 bg-purple-600 text-white rounded hover:bg-purple-700 transition"
            >
              <Plus className="w-3 h-3" />
              Add Field
            </button>
          </div>
        </div>

        {/* Tree / Flat Content */}
        <div className="p-2 max-h-[500px] overflow-auto" key={`tree-${customFields.length}`}>
          {viewMode === 'tree' && filteredSchema.map((node) => (
            <TreeNode
              key={node.id}
              node={node}
              columnConfig={columnConfig}
              setColumnConfig={setColumnConfig}
              expanded={expanded}
              toggleExpand={toggleExpand}
              highlight={searchQuery}
              onAddChild={handleAddChildField}
            />
          ))}

          {viewMode === 'flat' && (
            <table className="w-full text-sm">
              <thead className="bg-gray-50 sticky top-0">
                <tr>
                  <th className="w-8 px-2 py-1.5"></th>
                  <th className="text-left px-3 py-1.5 text-xs font-medium text-gray-600">Field</th>
                  <th className="text-left px-3 py-1.5 text-xs font-medium text-gray-600">Path</th>
                  <th className="text-left px-3 py-1.5 text-xs font-medium text-gray-600">Type</th>
                  <th className="text-left px-3 py-1.5 text-xs font-medium text-gray-600">Sample</th>
                </tr>
              </thead>
              <tbody>
                {flatLeaves.map((leaf) => {
                  const cfg = columnConfig.find((c) => c.id === leaf.id);
                  const color = TYPE_COLORS[leaf.type] || 'text-gray-500';
                  const Icon = TYPE_ICONS[leaf.type] || FileJson;
                  return (
                    <tr key={leaf.id} className="border-t border-gray-100 hover:bg-blue-50/40">
                      <td className="px-2 py-1.5">
                        <input
                          type="checkbox"
                          checked={cfg?.selected ?? false}
                          onChange={() =>
                            setColumnConfig((prev) =>
                              prev.map((c) => (c.id === leaf.id ? { ...c, selected: !c.selected } : c))
                            )
                          }
                          className="tree-node-checkbox"
                        />
                      </td>
                      <td className="px-3 py-1.5 font-medium text-gray-800 text-sm flex items-center gap-1.5">
                        <Icon className={`w-3.5 h-3.5 flex-shrink-0 ${color}`} />
                        {searchQuery ? highlightText(leaf.name, searchQuery) : leaf.name}
                        {cfg?.custom && (
                          <span className="text-xs px-1.5 py-0.5 rounded-full bg-purple-100 text-purple-700 font-medium">
                            Custom
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-1.5 font-mono text-xs text-gray-500">
                        {searchQuery ? highlightText(leaf.path, searchQuery) : leaf.path}
                      </td>
                      <td className="px-3 py-1.5">
                        <span className={`text-xs px-1.5 py-0.5 rounded-full font-mono ${color} bg-gray-100`}>
                          {leaf.spark_type || leaf.type}
                        </span>
                      </td>
                      <td className="px-3 py-1.5 text-xs text-gray-400 truncate max-w-[180px]" title={String(leaf.sample_value ?? '')}>
                        {leaf.sample_value !== null && leaf.sample_value !== undefined ? String(leaf.sample_value) : '—'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}

          {filteredSchema.length === 0 && searchQuery && (
            <div className="py-12 text-center text-gray-400 text-sm">
              No fields matching "<strong>{searchQuery}</strong>"
            </div>
          )}
        </div>
      </div>

      {/* Stats + Sample */}
      <div className="space-y-4">
        {/* Stats */}
        {stats && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
              <Database className="w-4 h-4" /> JSON Stats
            </h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between"><span className="text-gray-500">Records</span><span className="font-mono font-medium">{stats.record_count?.toLocaleString()}</span></div>
              <div className="flex justify-between"><span className="text-gray-500">Fields</span><span className="font-mono font-medium">{stats.field_count}</span></div>
              <div className="flex justify-between"><span className="text-gray-500">Max Depth</span><span className="font-mono font-medium">{stats.max_depth}</span></div>
              <div className="flex justify-between"><span className="text-gray-500">Has Nested</span><span className="font-mono font-medium">{stats.has_nested ? 'Yes' : 'No'}</span></div>
              <div className="flex justify-between"><span className="text-gray-500">Has Arrays</span><span className="font-mono font-medium">{stats.has_arrays ? 'Yes' : 'No'}</span></div>
            </div>
          </div>
        )}

        {/* Sample Data */}
        {sampleData && sampleData.length > 0 && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Sample Record</h3>
            <div className="overflow-auto max-h-[300px]">
              <pre className="text-xs font-mono text-gray-600 bg-gray-50 p-3 rounded-lg whitespace-pre-wrap">
                {JSON.stringify(sampleData[0], null, 2)}
              </pre>
            </div>
          </div>
        )}
      </div>

      {/* Add Custom Field Modal */}
      {showAddField && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-2xl p-6 w-full max-w-md">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900">Add Custom Field</h3>
              <button
                onClick={() => {
                  setShowAddField(false);
                  setAddFieldParent(null);
                  setNewField({ name: '', type: 'string' });
                }}
                className="text-gray-400 hover:text-gray-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              {/* Show parent context if adding to a parent */}
              {addFieldParent && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                  <p className="text-xs text-blue-600 font-medium mb-1">Adding field under:</p>
                  <p className="text-sm font-mono text-blue-900">{addFieldParent.path || 'Root'}</p>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Field Name *
                </label>
                <input
                  type="text"
                  value={newField.name}
                  onChange={(e) => setNewField({ ...newField, name: e.target.value })}
                  placeholder="e.g., customer_id"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                  autoFocus
                />
                <p className="text-xs text-gray-500 mt-1">
                  {addFieldParent
                    ? `Will create: ${addFieldParent.path ? addFieldParent.path + '.' : ''}${newField.name || '...'}`
                    : `Will create at root: ${newField.name || '...'}`
                  }
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Data Type
                </label>
                <select
                  value={newField.type}
                  onChange={(e) => setNewField({ ...newField, type: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-500"
                >
                  <option value="string">STRING</option>
                  <option value="integer">INTEGER</option>
                  <option value="long">LONG</option>
                  <option value="float">FLOAT</option>
                  <option value="boolean">BOOLEAN</option>
                  <option value="date">DATE</option>
                  <option value="timestamp">TIMESTAMP</option>
                </select>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  onClick={handleAddCustomField}
                  className="flex-1 px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 font-medium"
                >
                  Add Field
                </button>
                <button
                  onClick={() => {
                    setShowAddField(false);
                    setAddFieldParent(null);
                    setNewField({ name: '', type: 'string' });
                  }}
                  className="flex-1 px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 font-medium"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
