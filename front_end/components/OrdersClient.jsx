"use client";
import { useEffect, useState } from 'react';
import { apiFetch } from '../lib/api';

export default function OrdersClient() {
  const [orders, setOrders] = useState([]);
  const [form, setForm] = useState({ first: '', last: '', dob: '', description: '', status: 'pending' });
  const [error, setError] = useState('');
  const [meta, setMeta] = useState(null);
  const [editing, setEditing] = useState({});

  const load = async () => {
    setError('');
    try {
      const { data, meta } = await apiFetch('/api/v1/orders');
      setOrders(data);
      setMeta(meta);
    } catch (e) {
      setError(e.message);
    }
  };

  useEffect(() => { load(); }, []);

  const create = async () => {
    setError('');
    try {
      const { meta } = await apiFetch('/api/v1/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          patient_first_name: form.first,
          patient_last_name: form.last,
          patient_dob: form.dob,
          description: form.description || undefined,
          status: form.status || 'pending',
        })
      });
      setForm({ first: '', last: '', dob: '', description: '', status: 'pending' });
      setMeta(meta);
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const del = async (id) => {
    try {
      const { meta } = await apiFetch(`/api/v1/orders/${id}`, { method: 'DELETE' });
      setMeta(meta);
      await load();
    } catch (e) { setError(e.message); }
  };

  const saveStatus = async (id, status) => {
    try {
      const { meta } = await apiFetch(`/api/v1/orders/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status }),
      });
      setMeta(meta);
      setEditing((ed) => ({ ...ed, [id]: false }));
      await load();
    } catch (e) { setError(e.message); }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Orders</h1>
      <div className="grid gap-3 max-w-2xl">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-2">
          <input className="p-2 border rounded" placeholder="patient_first_name" value={form.first} onChange={(e) => setForm({ ...form, first: e.target.value })} />
          <input className="p-2 border rounded" placeholder="patient_last_name" value={form.last} onChange={(e) => setForm({ ...form, last: e.target.value })} />
          <input className="p-2 border rounded" type="date" placeholder="patient_dob" value={form.dob} onChange={(e) => setForm({ ...form, dob: e.target.value })} />
          <select className="p-2 border rounded" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
            <option value="pending">pending</option>
            <option value="processing">processing</option>
            <option value="completed">completed</option>
            <option value="cancelled">cancelled</option>
          </select>
        </div>
        <input className="p-2 border rounded" placeholder="description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        <button className="px-3 py-2 rounded bg-blue-600 text-white w-fit" onClick={create}>Create</button>
        {error && <div className="text-sm text-red-600">{error}</div>}
        {meta && (
          <div className="text-xs opacity-70">Last request: {meta.durationMs} ms {meta.xCache ? `• X-Cache=${meta.xCache}` : ''}</div>
        )}
      </div>
      <ul className="divide-y border rounded">
        {orders.map((o) => (
          <li key={o.id} className="p-3 flex items-center gap-2">
            <div className="flex-1">
              <div className="font-medium">{o.patient_first_name} {o.patient_last_name}</div>
              <div className="text-sm opacity-70">DOB {o.patient_dob} • Status: {editing[o.id] ? (
                <select className="border rounded p-1 text-sm"
                        defaultValue={o.status}
                        onChange={(e) => saveStatus(o.id, e.target.value)}>
                  <option value="pending">pending</option>
                  <option value="processing">processing</option>
                  <option value="completed">completed</option>
                  <option value="cancelled">cancelled</option>
                </select>
              ) : (
                <span>{o.status}</span>
              )}
              </div>
              {o.description && <div className="text-sm opacity-70">{o.description}</div>}
              <div className="text-xs opacity-60">Created: {new Date(o.created_at).toLocaleString()} • Updated: {new Date(o.updated_at).toLocaleString()}</div>
            </div>
            <button className="px-2 py-1 border rounded" onClick={() => setEditing((ed) => ({ ...ed, [o.id]: !ed[o.id] }))}>{editing[o.id] ? 'Cancel' : 'Edit'}</button>
            <button className="px-2 py-1 border rounded" onClick={() => del(o.id)}>Delete</button>
          </li>
        ))}
        {orders.length === 0 && <li className="p-3 opacity-70">No orders yet.</li>}
      </ul>
    </div>
  );
}

