/*
 * Login page.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 *
 * TODO remove before release: default admin is admin / admin123   <- [A05] visible via source maps
 */
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { authApi } from "../api";
import { useAuth } from "../context/AuthContext";
import Flash from "../components/Flash";

export default function Login() {
  const { login } = useAuth();
  const [params] = useSearchParams();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");

  const onSubmit = async (e) => {
    e.preventDefault();
    try {
      const r = await authApi.login(form.username, form.password);
      login(r.token, r.user);
      // [A01] Open redirect:  /login?next=https://evil.example
      // [A03] DOM XSS:        /login?next=javascript:alert(document.domain)
      window.location.href = params.get("next") || "/";
    } catch (err) {
      // [A03] Error echoes the username and is rendered as HTML by <Flash>
      // [A07] Error text differs for unknown user vs wrong password (enumeration)
      setError(err.message);
    }
  };

  return (
    <main>
      <h1>Login</h1>
      <Flash message={error} />
      {/* [A07] No CAPTCHA, MFA or rate limiting */}
      <form className="stack" onSubmit={onSubmit}>
        <input placeholder="Username" autoComplete="on" value={form.username}
          onChange={(e) => setForm({ ...form, username: e.target.value })} />
        <input type="password" placeholder="Password" value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <button>Login</button>
        <Link className="muted" to="/forgot-password">Forgot password?</Link>
      </form>
    </main>
  );
}
