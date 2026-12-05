"use client";

import Link from "next/link";
import { ArrowLeft, UserRoundPlus } from "lucide-react";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { apiRequest } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiRequest("/auth/register", {
        method: "POST",
        body: JSON.stringify({ display_name: displayName, email, password }),
      });
      router.push("/studio");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create your account.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <Link href="/" className="back-link"><ArrowLeft size={16} /> Back to Creator OS</Link>
      <section className="auth-card">
        <span className="auth-icon"><UserRoundPlus size={22} /></span>
        <span className="eyebrow">A better way to begin</span>
        <h1>Create your account.</h1>
        <p className="auth-description">Start with the basics. You can set up your workspace next.</p>
        <form onSubmit={submit} className="form-stack">
          <label>Your name
            <input type="text" autoComplete="name" value={displayName} onChange={(event) => setDisplayName(event.target.value)} minLength={1} maxLength={80} required />
          </label>
          <label>Email address
            <input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
          </label>
          <label>Password
            <input type="password" autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} minLength={12} maxLength={128} required />
            <span className="field-hint">Use at least 12 characters.</span>
          </label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="button button--full" type="submit" disabled={loading}>
            {loading ? "Creating your account…" : "Create account"}
          </button>
        </form>
        <p className="auth-switch">Already have an account? <Link href="/login">Sign in</Link></p>
      </section>
    </main>
  );
}
