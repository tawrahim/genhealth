"use client";
import { useEffect, useState } from 'react';
import { getBaseUrl } from '../lib/api';
import Protected from './Protected';

export default function SettingsClient() {
  const [apiBase, setApiBase] = useState('');
  const [strategy, setStrategy] = useState('llm');
  const [saved, setSaved] = useState('');
  const [attachAuth, setAttachAuth] = useState(true);

  useEffect(() => {
    const base = getBaseUrl();
    setApiBase(base);
    if (typeof window !== 'undefined') {
      const s = window.localStorage.getItem('defaultStrategy') || 'llm';
      setStrategy(s);
      const a = window.localStorage.getItem('attachAuth');
      setAttachAuth(a === null ? true : a !== 'false');
    }
  }, []);

  const save = () => {
    if (typeof window !== 'undefined') {
      if (apiBase) window.localStorage.setItem('apiBaseOverride', apiBase);
      window.localStorage.setItem('defaultStrategy', strategy);
      window.localStorage.setItem('attachAuth', attachAuth ? 'true' : 'false');
      setSaved('Saved!');
      setTimeout(() => setSaved(''), 1500);
    }
  };

  const clearOverride = () => {
    if (typeof window !== 'undefined') {
      window.localStorage.removeItem('apiBaseOverride');
      setApiBase(getBaseUrl());
    }
  };

  return (
    <Protected>
    <div className="space-y-6 max-w-xl">
      <h1 className="text-xl font-semibold">Settings</h1>
      <div className="grid gap-3">
        <label className="text-sm">API Base URL</label>
        <input className="p-2 border rounded" value={apiBase} onChange={(e) => setApiBase(e.target.value)} placeholder="https://your-api-url" />
        <div className="text-xs opacity-70">Defaults to NEXT_PUBLIC_API_BASE_URL. Override is stored locally.</div>
        <div>
          <button className="px-3 py-2 border rounded mr-2" onClick={clearOverride}>Clear Override</button>
        </div>
      </div>

      <div className="grid gap-3">
        <label className="text-sm">Default Extraction Strategy</label>
        <div className="flex items-center gap-3 text-sm">
          <label className="flex items-center gap-2">
            <input type="radio" name="defstrat" value="heuristic" checked={strategy==='heuristic'} onChange={() => setStrategy('heuristic')} /> Heuristic
          </label>
          <label className="flex items-center gap-2">
            <input type="radio" name="defstrat" value="llm" checked={strategy==='llm'} onChange={() => setStrategy('llm')} /> LLM
          </label>
        </div>
        <div className="text-xs opacity-70">This is used as the initial selection on the Extract page.</div>
      </div>

      <div className="grid gap-3">
        <label className="text-sm">Authorization</label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={attachAuth} onChange={(e) => setAttachAuth(e.target.checked)} />
          Attach auth token to requests (recommended)
        </label>
        <div className="text-xs opacity-70">Disable this for local testing against a backend that allows anonymous requests.</div>
      </div>

      <button className="px-3 py-2 rounded bg-blue-600 text-white" onClick={save}>Save</button>
      {saved && <span className="ml-2 text-sm opacity-80">{saved}</span>}
    </div>
    </Protected>
  );
}

