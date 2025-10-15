"use client";
import { useState, useEffect } from 'react';
import { getAuth } from 'firebase/auth';
import { app } from '../../lib/firebase';
import Protected from '../../components/Protected';

const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

export default function ExtractPage() {
  const [file, setFile] = useState(null);
  const [strategy, setStrategy] = useState('llm');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [timing, setTiming] = useState(null);

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const s = window.localStorage.getItem('defaultStrategy') || 'llm';
      if (s) setStrategy(s);
    }
  }, []);

  const submit = async () => {
    setError('');
    setResult(null);
    if (!file) { setError('Choose a PDF'); return; }
    try {
      const fd = new FormData();
      fd.append('file', file);
      const auth = getAuth(app);
      const user = auth.currentUser;
      const token = user ? await user.getIdToken() : null;
      const t0 = performance.now();
      const res = await fetch(`${BASE_URL}/api/v1/extract/patient?strategy=${strategy}`, {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: fd,
      });
      const t1 = performance.now();
      setTiming({ durationMs: Math.round(t1 - t0), xCache: res.headers.get('x-cache') });
      if (!res.ok) throw new Error(await res.text());
      setResult(await res.json());
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <Protected>
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-xl font-semibold">Extract Patient Fields</h1>
      <div className="grid gap-2">
        <input type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        <div className="flex items-center gap-3 text-sm">
          <label className="flex items-center gap-2">
            <input type="radio" name="strategy" value="heuristic" checked={strategy==='heuristic'} onChange={() => setStrategy('heuristic')} />
            Heuristic
          </label>
          <label className="flex items-center gap-2">
            <input type="radio" name="strategy" value="llm" checked={strategy==='llm'} onChange={() => setStrategy('llm')} />
            LLM
          </label>
        </div>
        <div className="text-xs opacity-70">Tip: set defaults in Settings.</div>
        <button className="px-3 py-2 rounded bg-blue-600 text-white w-fit" onClick={submit}>Upload & Extract</button>
        {error && <div className="text-sm text-red-600">{error}</div>}
        {timing && (<div className="text-xs opacity-70">Last request: {timing.durationMs} ms {timing.xCache ? `• X-Cache=${timing.xCache}` : ''}</div>)}
      </div>
      {result && (
        <div className="border rounded p-3">
          <div className="font-medium mb-2">Result</div>
          <pre className="text-sm whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
    </Protected>
  );
}
