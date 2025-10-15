"use client";
import { useEffect, useState } from 'react';
import { getAuth, onAuthStateChanged } from 'firebase/auth';
import { useRouter } from 'next/navigation';
import { app } from '../lib/firebase';

export default function Protected({ children }) {
  const [ready, setReady] = useState(false);
  const router = useRouter();
  useEffect(() => {
    const auth = getAuth(app);
    return onAuthStateChanged(auth, (u) => {
      if (!u) {
        router.replace('/login');
      } else {
        setReady(true);
      }
    });
  }, [router]);
  if (!ready) return <div className="p-6 opacity-70">Checking auth…</div>;
  return children;
}

