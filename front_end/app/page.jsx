"use client";
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { getAuth, onAuthStateChanged } from 'firebase/auth';
import { app } from '../lib/firebase';

export default function Home() {
  const [user, setUser] = useState(null);
  useEffect(() => {
    const auth = getAuth(app);
    return onAuthStateChanged(auth, setUser);
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">GenHealth UI</h1>
      <p className="opacity-80">Interact with the backend Orders API and Extraction service.</p>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {user ? (
          <>
            <Link href="/orders" className="border rounded-lg p-4 hover:bg-black/5 dark:hover:bg-white/10">
              <div className="font-medium">Orders</div>
              <div className="opacity-70 text-sm">Create, list, update, delete</div>
            </Link>
            <Link href="/extract" className="border rounded-lg p-4 hover:bg-black/5 dark:hover:bg-white/10">
              <div className="font-medium">Extract</div>
              <div className="opacity-70 text-sm">Upload a PDF and extract patient fields</div>
            </Link>
            <Link href="/settings" className="border rounded-lg p-4 hover:bg-black/5 dark:hover:bg-white/10">
              <div className="font-medium">Settings</div>
              <div className="opacity-70 text-sm">API base, strategy, attach auth</div>
            </Link>
          </>
        ) : (
          <Link href="/login" className="border rounded-lg p-4 hover:bg-black/5 dark:hover:bg-white/10">
            <div className="font-medium">Login</div>
            <div className="opacity-70 text-sm">Firebase email/password</div>
          </Link>
        )}
      </div>
      <div className="text-sm opacity-70">{user ? `Signed in as ${user.email}` : 'Not signed in'}</div>
    </div>
  );
}
