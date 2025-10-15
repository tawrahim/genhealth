"use client";
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { getAuth, signInWithEmailAndPassword, createUserWithEmailAndPassword } from 'firebase/auth';
import { app } from '../../lib/firebase';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');

  const auth = getAuth(app);
  const router = useRouter();

  const onSignIn = async () => {
    setMessage('');
    try {
      const cred = await signInWithEmailAndPassword(auth, email, password);
      const token = await cred.user.getIdToken();
      setMessage('Signed in — redirecting…');
      router.replace('/');
    } catch (e) {
      setMessage(e.message);
    }
  };

  const onSignUp = async () => {
    setMessage('');
    try {
      await createUserWithEmailAndPassword(auth, email, password);
      setMessage('User created. Now sign in.');
    } catch (e) {
      setMessage(e.message);
    }
  };

  return (
    <div className="max-w-md space-y-4">
      <h1 className="text-xl font-semibold">Login</h1>
      <input className="w-full p-2 border rounded" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
      <input className="w-full p-2 border rounded" type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
      <div className="flex gap-2">
        <button className="px-3 py-2 rounded bg-blue-600 text-white" onClick={onSignIn}>Sign In</button>
        <button className="px-3 py-2 rounded bg-gray-700 text-white" onClick={onSignUp}>Sign Up</button>
      </div>
      {message && <div className="text-sm opacity-80">{message}</div>}
      <p className="text-sm opacity-70">After sign in, visit Orders/Extract — the UI will attach your ID token.</p>
    </div>
  );
}
