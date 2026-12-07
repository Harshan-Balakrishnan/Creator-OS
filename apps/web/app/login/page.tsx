"use client";

import Link from "next/link";
import { ArrowLeft, Fingerprint, Languages, LockKeyhole, ShieldCheck } from "lucide-react";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { apiRequest } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const backendConnected = process.env.NEXT_PUBLIC_BACKEND_CONNECTED === "true";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiRequest("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      router.push("/studio");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to sign in.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <Link href="/" className="back-link"><ArrowLeft size={16} /> Back to Creator OS</Link>
      <div className="auth-layout">
        <section className="auth-story">
          <Link href="/" className="brand-mark" aria-label="Creator OS home">
            <span className="brand-symbol"><span className="brand-glyph">C</span></span>
            <span>creator<span className="brand-light">OS</span></span>
          </Link>
          <span className="auth-story__kicker">YOUR VOICE. YOUR SPACE. YOUR RULES.</span>
          <h2>Make room for the ideas <span>only you can bring.</span></h2>
          <p>Creator OS helps you turn what you know into thoughtful content. Start with a voice note, shape your brand and keep every decision in your hands.</p>
          <div className="auth-story__points">
            <span><ShieldCheck size={15} /> Private workspace by design</span>
            <span><Languages size={15} /> English, Sinhala and Tamil priorities</span>
            <span><Fingerprint size={15} /> Human approval before publishing</span>
          </div>
        </section>
        <section className="auth-card">
          <span className="auth-icon"><LockKeyhole size={22} /></span>
          <span className="eyebrow">WELCOME BACK</span>
          <h1>Sign in to your studio.</h1>
          <p className="auth-description">Your ideas and workspace are waiting for you.</p>
          <form onSubmit={submit} className="form-stack">
            <label>Email address
              <input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
            </label>
            <label>Password
              <input type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required />
            </label>
            {error && <p className="form-error" role="alert">{error}</p>}
            <button className="button button--full" type="submit" disabled={loading}>
              {loading ? "Signing in…" : "Sign in"}
            </button>
          </form>
          <p className="auth-switch">New to Creator OS? <Link href="/register">Create an account</Link></p>
          {!backendConnected && (
            <p className="auth-preview-note" role="status">
              Private preview: secure account services are not connected yet. Your information will not be stored until the backend is enabled.
            </p>
          )}
          <p className="auth-security-note"><ShieldCheck size={13} /> Your credentials are sent only to your configured Creator OS service.</p>
        </section>
      </div>
    </main>
  );
}
