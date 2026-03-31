import React, { useState, useRef, useEffect } from 'react';
import {
  MessageCircle, X, Send, Loader2, Bot, User, Sparkles,
  Key, CheckCircle2, AlertCircle, Lightbulb, Trash2, Minimize2, Maximize2,
  Pencil, Code2
} from 'lucide-react';
import { aiChat, testClaude } from '../services/api';

const QUICK_PROMPTS = [
  { label: 'Explain my schema', prompt: 'Explain my JSON schema structure. What are the main entities and relationships?' },
  { label: 'Suggest columns', prompt: 'Which columns should I select for a typical analytics warehouse table? Why?' },
  { label: 'Best load mode?', prompt: 'What load mode should I use (overwrite vs append vs merge)? When is each appropriate?' },
  { label: 'Merge key tips', prompt: 'How do I pick good merge keys for incremental loading? What should I consider?' },
  { label: 'Optimize PySpark', prompt: 'Any tips to optimize the PySpark notebook for large JSON files?' },
];

const CELL_EDIT_PROMPTS = [
  { label: 'Fix source path', prompt: 'Update the source_path in cell 1 to use the correct Fabric Lakehouse path format (Files/raw/...)' },
  { label: 'Add error handling', prompt: 'Add try/except error handling to all cells that read or write data' },
  { label: 'Add data quality checks', prompt: 'Add a new cell with data quality checks (null counts, row counts, duplicate detection)' },
];

export default function AiChat({ appContext, cells = [], onCellsUpdate }) {
  const [isOpen, setIsOpen] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [apiKey, setApiKey] = useState(() => localStorage.getItem('anthropic_api_key') || '');
  const [apiKeyValid, setApiKeyValid] = useState(null);
  const [showSettings, setShowSettings] = useState(false);
  const [cellEditToast, setCellEditToast] = useState(null);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Focus input when chat opens
  useEffect(() => {
    if (isOpen && !isMinimized && apiKeyValid) {
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [isOpen, isMinimized, apiKeyValid]);

  const saveApiKey = (key) => {
    setApiKey(key);
    localStorage.setItem('anthropic_api_key', key);
    setApiKeyValid(null);
  };

  const handleTestKey = async () => {
    if (!apiKey.trim()) return;
    setLoading(true);
    try {
      const res = await testClaude(apiKey);
      setApiKeyValid(res.success);
      if (res.success) {
        setShowSettings(false);
        // Add welcome message
        if (messages.length === 0) {
          setMessages([{
            role: 'assistant',
            content: "Hi! I'm your AI assistant for the JSON → Fabric Pipeline Builder. I can help you:\n\n- **Understand** your JSON schema structure\n- **Recommend** which columns to select\n- **Edit notebook cells** — just tell me what to change!\n- **Suggest** optimal load modes and merge keys\n- **Troubleshoot** Fabric deployment issues\n\nAsk me anything, or try one of the quick prompts below!",
          }]);
        }
      }
    } catch (err) {
      setApiKeyValid(false);
    }
    setLoading(false);
  };

  const sendMessage = async (text) => {
    const userMsg = text || input.trim();
    if (!userMsg || loading) return;

    const newMessages = [...messages, { role: 'user', content: userMsg }];
    setMessages(newMessages);
    setInput('');
    setLoading(true);

    try {
      // Build chat history for Claude (only role + content)
      const chatHistory = newMessages.map((m) => ({
        role: m.role,
        content: m.content,
      }));

      // Send cells if we have them (enables cell editing)
      const cellsToSend = cells?.length > 0 ? cells : null;

      const res = await aiChat(chatHistory, appContext, apiKey, cellsToSend);

      const assistantMsg = { role: 'assistant', content: res.reply };

      // Handle cell edits from Claude
      if (res.cell_edits && res.cell_edits.length > 0 && onCellsUpdate) {
        const editCount = res.cell_edits.length;
        const updatedCells = [...cells];

        for (const edit of res.cell_edits) {
          if (edit.cell_index === -1) {
            // Add new cell
            updatedCells.push({
              title: edit.title || `Custom Cell ${updatedCells.length + 1}`,
              code: edit.new_code,
            });
          } else if (edit.cell_index >= 0 && edit.cell_index < updatedCells.length) {
            // Update existing cell
            updatedCells[edit.cell_index] = {
              ...updatedCells[edit.cell_index],
              code: edit.new_code,
              ...(edit.title ? { title: edit.title } : {}),
            };
          }
        }

        onCellsUpdate(updatedCells);

        // Annotate the message so user sees what happened
        const editSummary = res.cell_edits.map(e =>
          e.cell_index === -1
            ? `Added new cell "${e.title || 'Custom'}"`
            : `Updated cell ${e.cell_index + 1}`
        ).join(', ');

        assistantMsg.cellEdits = res.cell_edits;
        assistantMsg.editSummary = editSummary;

        // Show toast
        setCellEditToast(`${editCount} cell${editCount > 1 ? 's' : ''} updated in notebook`);
        setTimeout(() => setCellEditToast(null), 4000);
      }

      setMessages([...newMessages, assistantMsg]);
    } catch (err) {
      setMessages([
        ...newMessages,
        { role: 'assistant', content: `**Error:** ${err.response?.data?.error || err.message}`, isError: true },
      ]);
    }
    setLoading(false);
  };

  const clearChat = () => {
    setMessages([{
      role: 'assistant',
      content: "Chat cleared! How can I help you with your pipeline?",
    }]);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // Floating button (always visible — toggles chat open/close)
  const fabButton = (
    <button
      onClick={() => { setIsOpen((v) => !v); setIsMinimized(false); }}
      className={`fixed bottom-6 left-6 w-14 h-14 text-white rounded-full shadow-lg hover:shadow-xl transition-all hover:scale-105 flex items-center justify-center z-[60] group ${
        isOpen
          ? 'bg-gradient-to-br from-red-500 to-pink-600'
          : 'bg-gradient-to-br from-purple-600 to-blue-600'
      }`}
      title={isOpen ? 'Close AI Assistant' : 'AI Assistant'}
    >
      {isOpen ? (
        <X className="w-6 h-6" />
      ) : (
        <>
          <Sparkles className="w-6 h-6 group-hover:animate-pulse" />
          <span className="absolute -top-1 -right-1 w-4 h-4 bg-green-500 rounded-full border-2 border-white" />
        </>
      )}
    </button>
  );

  if (!isOpen) {
    return fabButton;
  }

  // Minimized bar
  if (isMinimized) {
    return (
      <div className="fixed bottom-6 left-6 bg-white rounded-xl shadow-lg border border-gray-200 z-50 flex items-center gap-3 px-4 py-2">
        <Bot className="w-5 h-5 text-purple-600" />
        <span className="text-sm font-medium text-gray-700">AI Assistant</span>
        <button onClick={() => setIsMinimized(false)} className="p-1 text-gray-400 hover:text-gray-600">
          <Maximize2 className="w-4 h-4" />
        </button>
        <button onClick={() => setIsOpen(false)} className="p-1 text-gray-400 hover:text-red-500">
          <X className="w-4 h-4" />
        </button>
      </div>
    );
  }

  return (
    <>
    {/* Backdrop — click to close */}
    <div
      className="fixed inset-0 z-40 bg-black/10"
      onClick={() => setIsOpen(false)}
    />
    {/* FAB button (shows X when open) */}
    {fabButton}
    {/* Cell edit toast notification */}
    {cellEditToast && (
      <div className="fixed top-6 right-6 z-[70] bg-green-600 text-white px-4 py-2 rounded-lg shadow-lg flex items-center gap-2 text-sm animate-bounce">
        <Pencil className="w-4 h-4" />
        {cellEditToast}
      </div>
    )}
    <div className="fixed bottom-6 left-6 w-[420px] h-[600px] bg-white rounded-2xl shadow-2xl border border-gray-200 z-50 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-purple-600 to-blue-600 px-4 py-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-2">
          <Bot className="w-5 h-5 text-white" />
          <span className="text-white font-semibold text-sm">AI Assistant</span>
          <span className="text-purple-200 text-xs">Claude</span>
          {cells?.length > 0 && (
            <span className="text-[10px] bg-green-500/80 text-white px-1.5 py-0.5 rounded-full flex items-center gap-0.5">
              <Code2 className="w-2.5 h-2.5" /> {cells.length} cells
            </span>
          )}
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-1.5 text-white/70 hover:text-white rounded"
            title="API Settings"
          >
            <Key className="w-4 h-4" />
          </button>
          <button onClick={clearChat} className="p-1.5 text-white/70 hover:text-white rounded" title="Clear Chat">
            <Trash2 className="w-4 h-4" />
          </button>
          <button onClick={() => setIsMinimized(true)} className="p-1.5 text-white/70 hover:text-white rounded">
            <Minimize2 className="w-4 h-4" />
          </button>
          <button onClick={() => setIsOpen(false)} className="p-1.5 text-white/70 hover:text-white rounded">
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* API Key Settings Panel */}
      {(showSettings || !apiKeyValid) && (
        <div className="px-4 py-3 bg-gray-50 border-b border-gray-200 flex-shrink-0">
          <label className="text-xs font-medium text-gray-600 mb-1.5 block flex items-center gap-1">
            <Key className="w-3 h-3" /> Anthropic API Key
          </label>
          <div className="flex gap-2">
            <input
              type="password"
              value={apiKey}
              onChange={(e) => saveApiKey(e.target.value)}
              placeholder="sk-ant-api03-..."
              className="flex-1 text-xs border border-gray-300 rounded-lg px-3 py-1.5 focus:ring-2 focus:ring-purple-500 focus:border-purple-500"
            />
            <button
              onClick={handleTestKey}
              disabled={!apiKey.trim() || loading}
              className="px-3 py-1.5 text-xs font-medium bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:opacity-40"
            >
              {loading ? <Loader2 className="w-3 h-3 animate-spin" /> : 'Test'}
            </button>
          </div>
          {apiKeyValid === true && (
            <p className="text-xs text-green-600 mt-1 flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3" /> Connected to Claude API
            </p>
          )}
          {apiKeyValid === false && (
            <p className="text-xs text-red-600 mt-1 flex items-center gap-1">
              <AlertCircle className="w-3 h-3" /> Invalid API key. Check and try again.
            </p>
          )}
          <p className="text-[10px] text-gray-400 mt-1">
            Same API key pattern as the Oracle → Fabric converter. Stored in browser only.
          </p>
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-auto px-4 py-3 space-y-3">
        {messages.length === 0 && apiKeyValid && (
          <div className="text-center py-8 text-gray-400 text-sm">
            <Sparkles className="w-8 h-8 mx-auto mb-2 text-purple-300" />
            <p>Ask me anything about your JSON pipeline!</p>
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-2 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role === 'assistant' && (
              <div className="w-7 h-7 rounded-full bg-purple-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                <Bot className="w-4 h-4 text-purple-600" />
              </div>
            )}
            <div
              className={`max-w-[85%] rounded-xl px-3 py-2 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-blue-600 text-white rounded-br-sm'
                  : msg.isError
                  ? 'bg-red-50 text-red-700 border border-red-200 rounded-bl-sm'
                  : 'bg-gray-100 text-gray-800 rounded-bl-sm'
              }`}
            >
              {/* Simple markdown-ish rendering */}
              {msg.content.split('\n').map((line, j) => (
                <p key={j} className={j > 0 ? 'mt-1.5' : ''}>
                  {line.split(/(\*\*[^*]+\*\*|`[^`]+`)/).map((part, k) => {
                    if (part.startsWith('**') && part.endsWith('**'))
                      return <strong key={k}>{part.slice(2, -2)}</strong>;
                    if (part.startsWith('`') && part.endsWith('`'))
                      return <code key={k} className="bg-gray-200/60 text-purple-700 px-1 rounded text-xs">{part.slice(1, -1)}</code>;
                    return <span key={k}>{part}</span>;
                  })}
                </p>
              ))}
              {/* Cell edit badge */}
              {msg.cellEdits && (
                <div className="mt-2 flex items-center gap-1.5 px-2 py-1 bg-green-100 text-green-700 rounded-md text-xs border border-green-200">
                  <Pencil className="w-3 h-3" />
                  <span className="font-medium">Notebook updated:</span>
                  <span>{msg.editSummary}</span>
                </div>
              )}
            </div>
            {msg.role === 'user' && (
              <div className="w-7 h-7 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                <User className="w-4 h-4 text-blue-600" />
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="flex gap-2 items-start">
            <div className="w-7 h-7 rounded-full bg-purple-100 flex items-center justify-center flex-shrink-0">
              <Bot className="w-4 h-4 text-purple-600" />
            </div>
            <div className="bg-gray-100 rounded-xl px-4 py-3 rounded-bl-sm">
              <div className="flex gap-1">
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Quick Prompts */}
      {messages.length <= 1 && apiKeyValid && (
        <div className="px-4 pb-2 flex-shrink-0">
          <div className="flex items-center gap-1 text-xs text-gray-400 mb-1.5">
            <Lightbulb className="w-3 h-3" /> Quick prompts
          </div>
          <div className="flex flex-wrap gap-1.5">
            {QUICK_PROMPTS.map((qp) => (
              <button
                key={qp.label}
                onClick={() => sendMessage(qp.prompt)}
                disabled={loading}
                className="px-2.5 py-1 text-xs bg-purple-50 text-purple-700 rounded-full hover:bg-purple-100 transition border border-purple-200 disabled:opacity-40"
              >
                {qp.label}
              </button>
            ))}
          </div>
          {cells?.length > 0 && (
            <>
              <div className="flex items-center gap-1 text-xs text-gray-400 mt-2 mb-1.5">
                <Code2 className="w-3 h-3" /> Edit notebook cells
              </div>
              <div className="flex flex-wrap gap-1.5">
                {CELL_EDIT_PROMPTS.map((qp) => (
                  <button
                    key={qp.label}
                    onClick={() => sendMessage(qp.prompt)}
                    disabled={loading}
                    className="px-2.5 py-1 text-xs bg-green-50 text-green-700 rounded-full hover:bg-green-100 transition border border-green-200 disabled:opacity-40"
                  >
                    <Pencil className="w-2.5 h-2.5 inline mr-1" />
                    {qp.label}
                  </button>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {/* Input */}
      {apiKeyValid && (
        <div className="px-4 py-3 border-t border-gray-200 flex-shrink-0">
          <div className="flex gap-2">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about your JSON schema, columns, PySpark, Fabric..."
              rows={1}
              className="flex-1 border border-gray-300 rounded-xl px-3 py-2 text-sm resize-none focus:ring-2 focus:ring-purple-500 focus:border-purple-500 max-h-20"
              style={{ minHeight: '36px' }}
            />
            <button
              onClick={() => sendMessage()}
              disabled={!input.trim() || loading}
              className="p-2 bg-purple-600 text-white rounded-xl hover:bg-purple-700 disabled:opacity-40 disabled:cursor-not-allowed transition self-end"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            </button>
          </div>
        </div>
      )}
    </div>
    </>
  );
}
