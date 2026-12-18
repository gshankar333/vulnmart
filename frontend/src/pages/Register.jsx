/*
 * Registration page.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { authApi } from "../api";
import { useAuth } from "../context/AuthContext";
import Flash from "../components/Flash";

export default function Register() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");

  const onSubmit = async (e) => {
    e.preventDefault();
    // Every form field (including the hidden ones) is sent to the API as-is
    const body = Object.fromEntries(new FormData(e.target).entries());
    try {
      const r = await authApi.register(body);
      login(r.token, r.user);
      navigate("/");
    } catch (err) {
      // [A05] Raw database error (e.g. UNIQUE constraint) shown to the user
      setError(err.message + (err.data && err.data.detail ? ` - ${err.data.detail}` : ""));
    }
  };

  return (
    <main>
      <h1>Create an account</h1>
      <Flash message={error} />
      <form className="stack" onSubmit={onSubmit}>
        <input name="username" placeholder="Username" required />
        <input name="email" placeholder="Email" required />
        {/* [A07] No password strength requirements */}
        <input name="password" type="password" placeholder="Password" required />
        <input name="full_name" placeholder="Full name" />
        <input name="phone" placeholder="Phone" />
        {/* [API3 / A04] Mass assignment: hidden fields persisted by the API - edit them in DevTools */}
        <input type="hidden" name="role" defaultValue="user" />
        <input type="hidden" name="balance" defaultValue="100" />
        <button>Register</button>
      </form>
    </main>
  );
}
