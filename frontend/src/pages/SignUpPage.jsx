import React, { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff } from "lucide-react";
import { api, saveSession } from "../api/client";

function strength(password) {
  let score = 0;
  if (password.length >= 8) score += 1;
  if (password.length >= 12) score += 1;
  if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1;
  if (/\d/.test(password)) score += 1;
  if (/[^A-Za-z0-9]/.test(password)) score += 1;
  if (score <= 1) return { label: "Weak", width: "20%" };
  if (score <= 3) return { label: "Fair", width: "55%" };
  return { label: "Strong", width: "100%" };
}

export default function SignUpPage({ notify, onSignedIn }) {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [remember, setRemember] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const meter = useMemo(() => strength(password), [password]);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (name.trim().length < 2) {
      setError("Enter your full name.");
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError("Enter a valid email address.");
      return;
    }
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError("Use at least 8 characters with a letter and a number.");
      return;
    }
    if (password !== confirm) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      const res = await api.register({ email: email.trim(), name: name.trim(), password });
      saveSession(res.access_token, res.user, remember);
      onSignedIn(res.user);
      notify("Account created. Your workspace is empty until you add an event.");
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card auth-card" onSubmit={submit}>
      <h1 style={{ margin: "0 0 6px", fontSize: 22 }}>Create an account</h1>
      <p style={{ margin: "0 0 16px", color: "var(--text-secondary)", fontSize: 14 }}>
        This account gets its own events, documents, and reports.
      </p>
      {error && <div className="badge badge-error" style={{ marginBottom: 12, display: "inline-flex" }}>{error}</div>}
      <label className="form-field">
        <span>Full name</span>
        <input className="input" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <label className="form-field">
        <span>Email address</span>
        <input className="input" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <label className="form-field">
        <span>Password</span>
        <div style={{ display: "flex", gap: 8 }}>
          <input className="input" type={showPassword ? "text" : "password"} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <button type="button" className="btn btn-secondary" onClick={() => setShowPassword((v) => !v)} aria-label={showPassword ? "Hide password" : "Show password"}>
            {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        </div>
        {password && (
          <div style={{ marginTop: 6 }}>
            <div style={{ height: 6, background: "#e2e8f0", borderRadius: 99 }}>
              <div style={{ height: 6, width: meter.width, background: "var(--brand-primary)", borderRadius: 99 }} />
            </div>
            <span style={{ fontSize: 12, color: "var(--text-muted)" }}>{meter.label}</span>
          </div>
        )}
      </label>
      <label className="form-field">
        <span>Confirm password</span>
        <input className="input" type={showPassword ? "text" : "password"} autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} />
      </label>
      <label style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 14, marginBottom: 14 }}>
        <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
        Remember me on this browser
      </label>
      <button type="submit" className="btn btn-primary" disabled={busy}>{busy ? "Creating account..." : "Create account"}</button>
      <p style={{ margin: "14px 0 0", fontSize: 14 }}>
        Already registered? <Link to="/signin">Sign in</Link>
      </p>
    </form>
  );
}
