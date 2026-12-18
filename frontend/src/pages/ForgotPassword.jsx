/*
 * Password reset (request code, then reset).
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 * [A04 / A07] 4-digit code, no expiry, unlimited attempts on the API side.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { authApi } from "../api";
import Flash from "../components/Flash";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [reset, setReset] = useState({ email: "", code: "", new_password: "" });
  const [flash, setFlash] = useState({ message: "", ok: false });
  const [done, setDone] = useState(false);

  const requestCode = async (e) => {
    e.preventDefault();
    try {
      const r = await authApi.forgotPassword(email);
      setFlash({ message: r.message, ok: true });
      setReset((s) => ({ ...s, email }));
    } catch (err) {
      setFlash({ message: err.message }); // [A07] reveals whether the email exists
    }
  };

  const doReset = async (e) => {
    e.preventDefault();
    try {
      const r = await authApi.resetPassword(reset.email, reset.code, reset.new_password);
      setFlash({ message: r.message, ok: true });
      setDone(true);
    } catch (err) {
      setFlash({ message: err.message });
    }
  };

  return (
    <main>
      <h1>Reset your password</h1>
      <Flash {...flash} />
      {done && <p><Link to="/login">Go to login</Link></p>}
      <div className="two">
        <form className="stack card" onSubmit={requestCode}>
          <h2>1. Request a code</h2>
          <input placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
          <button>Send 4-digit code</button>
        </form>
        <form className="stack card" onSubmit={doReset}>
          <h2>2. Enter the code</h2>
          <input placeholder="Email" value={reset.email} onChange={(e) => setReset({ ...reset, email: e.target.value })} />
          <input placeholder="0000" maxLength={4} value={reset.code} onChange={(e) => setReset({ ...reset, code: e.target.value })} />
          <input type="password" placeholder="New password" value={reset.new_password}
            onChange={(e) => setReset({ ...reset, new_password: e.target.value })} />
          <button>Reset password</button>
        </form>
      </div>
    </main>
  );
}
