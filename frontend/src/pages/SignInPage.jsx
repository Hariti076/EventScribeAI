import React, { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Eye, EyeOff } from "lucide-react";
import { api, saveSession } from "../api/client";

export default function SignInPage({ notify, onSignedIn }) {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!email.trim() || !password) {
      setError("Enter your email and password.");
      return;
    }
    setBusy(true);
    try {
      const res = await api.login(email.trim(), password, remember);
      saveSession(res.access_token, res.user, remember);
      onSignedIn(res.user);
      notify(`Signed in as ${res.user.name}.`);
      const next = params.get("next");
      navigate(next && next.startsWith("/") ? next : "/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card auth-card" onSubmit={submit}>
      <h1 style={{ margin: "0 0 6px", fontSize: 22 }}>Sign in</h1>
      <p style={{ margin: "0 0 16px", color: "var(--text-secondary)", fontSize: 14 }}>
        Use the account that owns your events and reports.
      </p>
      {error && <div className="badge badge-error" style={{ marginBottom: 12, display: "inline-flex" }}>{error}</div>}
      <label className="form-field">
        <span>Email address</span>
        <input className="input" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <label className="form-field">
        <span>Password</span>
        <div style={{ display: "flex", gap: 8 }}>
          <input className="input" type={showPassword ? "text" : "password"} autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <button type="button" className="btn btn-secondary" onClick={() => setShowPassword((v) => !v)} aria-label={showPassword ? "Hide password" : "Show password"}>
            {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        </div>
      </label>
      <label style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 14, marginBottom: 14 }}>
        <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
        Remember me on this browser
      </label>
      <button type="submit" className="btn btn-primary" disabled={busy}>{busy ? "Signing in..." : "Sign in"}</button>
      <p style={{ margin: "14px 0 0", fontSize: 14 }}>
        New here? <Link to="/signup">Create an account</Link>
      </p>
      <p style={{ margin: "8px 0 0", fontSize: 12, color: "var(--text-muted)" }}>
        Existing workshop records stay with organizer@eventscribe.local.
      </p>
    </form>
  );
}
