"use client";
import Link from 'next/link';
import { useTheme } from './ThemeProvider';
import { useEffect, useState } from 'react';
import { getAuth, onAuthStateChanged, signOut } from 'firebase/auth';
import { app } from '../lib/firebase';

export default function Header() {
  const { theme, toggle } = useTheme();
  const [email, setEmail] = useState(null);
  const auth = getAuth(app);
  useEffect(() => {
    return onAuthStateChanged(auth, (u) => setEmail(u?.email || null));
  }, []);

  const doLogout = async () => {
    try { await signOut(auth); } catch (e) { console.error(e); }
  };
  return (
    <header className="border-b sticky top-0 backdrop-blur bg-white/60 dark:bg-black/40 z-10">
      <div className="max-w-5xl mx-auto p-3 flex items-center gap-4">
        <Link href="/" className="font-semibold">GenHealth</Link>
        <nav className="flex items-center gap-3 text-sm opacity-90">
          {email ? (
            <>
              <Link href="/orders">Orders</Link>
              <Link href="/extract">Extract</Link>
              <Link href="/settings">Settings</Link>
            </>
          ) : null}
          {!email && <Link href="/login">Login</Link>}
        </nav>
        <div className="ml-auto flex items-center gap-3 text-sm opacity-80">
          {email ? (
            <>
              <span>{email}</span>
              <button onClick={doLogout} className="px-2 py-1 border rounded">Logout</button>
            </>
          ) : (
            <span>Guest</span>
          )}
          <button onClick={toggle} className="px-2 py-1 border rounded">
            {theme === 'dark' ? 'Light' : 'Dark'}
          </button>
        </div>
      </div>
    </header>
  );
}
