/*
 * Profile: details, edit, avatar, wallet transfer, greeting card.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
import { useEffect, useState } from "react";
import { miscApi, usersApi, walletApi } from "../api";
import { useAuth } from "../context/AuthContext";
import Flash from "../components/Flash";
import { money } from "../utils/prefs";

const EDITABLE = ["full_name", "email", "phone", "address", "credit_card"];

export default function Profile() {
  const { user, refresh } = useAuth();
  const [flash, setFlash] = useState({ message: "", ok: false });
  const [form, setForm] = useState({});
  const [transfer, setTransfer] = useState({ to: "", amount: "" });
  const [card, setCard] = useState({ recipient: "", message: "" });
  const [cardHtml, setCardHtml] = useState("");

  useEffect(() => {
    refresh();
  }, [refresh]);

  useEffect(() => {
    if (user) setForm(Object.fromEntries(EDITABLE.map((k) => [k, user[k] || ""])));
  }, [user]);

  const ok = (message) => setFlash({ message, ok: true });
  const fail = (err) => setFlash({ message: err.message });

  const save = async (e) => {
    e.preventDefault();
    // [API3] The API also accepts role / balance / is_admin here - try adding them in DevTools
    const body = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== ""));
    try {
      await usersApi.updateMe(body);
      await refresh();
      ok("Saved");
    } catch (err) {
      fail(err);
    }
  };

  const upload = async (e) => {
    e.preventDefault();
    try {
      // [A04] Any file type accepted; served back from the same origin
      const r = await usersApi.uploadAvatar(new FormData(e.target));
      await refresh();
      ok(`Uploaded to <a href="${r.url}">${r.url}</a>`);
    } catch (err) {
      fail(err);
    }
  };

  const send = async (e) => {
    e.preventDefault();
    try {
      // [API6] Negative amounts are accepted by the API
      const r = await walletApi.transfer(Number(transfer.to), Number(transfer.amount));
      await refresh();
      ok(`Sent ${money(r.amount)}. New balance ${money(r.new_balance)}`);
    } catch (err) {
      fail(err);
    }
  };

  const preview = async (e) => {
    e.preventDefault();
    try {
      // [A03] Server-side template injection: try recipient = {{7*7}}
      const r = await miscApi.greetingCard(card.recipient, card.message);
      setCardHtml(r.html);
    } catch (err) {
      fail(err);
    }
  };

  if (!user) return <main>Loading...</main>;

  return (
    <main>
      <h1>My profile</h1>
      <Flash {...flash} />
      <div className="two">
        <div className="card">
          <h2>Account</h2>
          {user.avatar && <img src={user.avatar} alt="avatar" style={{ maxWidth: 120 }} />}
          {/* [A02 / API3] Every field the API returns - SSN, full card, password hash, API key - is displayed.
              [A03] Values rendered as HTML (stored XSS via full_name / address). */}
          <table>
            <tbody>
              {Object.entries(user).map(([k, v]) => (
                <tr key={k}>
                  <th>{k}</th>
                  <td dangerouslySetInnerHTML={{ __html: v == null ? "" : String(v) }} />
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h2>Edit details</h2>
          <form className="stack" onSubmit={save}>
            {EDITABLE.map((k) => (
              <input key={k} placeholder={k} value={form[k] || ""} onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
            ))}
            <input type="password" placeholder="New password (optional)" value={form.password || ""}
              onChange={(e) => setForm({ ...form, password: e.target.value })} />
            <button>Save</button>
          </form>

          <h2>Avatar</h2>
          <form className="stack" onSubmit={upload}>
            <input type="file" name="file" />
            <button>Upload</button>
          </form>
        </div>
      </div>

      <div className="two">
        <div className="card">
          <h2>Send money to a friend</h2>
          <form className="stack" onSubmit={send}>
            <input type="number" placeholder="Recipient user ID" value={transfer.to}
              onChange={(e) => setTransfer({ ...transfer, to: e.target.value })} />
            <input type="number" step="0.01" placeholder="Amount" value={transfer.amount}
              onChange={(e) => setTransfer({ ...transfer, amount: e.target.value })} />
            <button>Transfer</button>
          </form>
        </div>
        <div className="card">
          <h2>Gift greeting card</h2>
          <form className="stack" onSubmit={preview}>
            <input placeholder="Recipient name" value={card.recipient} onChange={(e) => setCard({ ...card, recipient: e.target.value })} />
            <textarea rows={2} placeholder="Your message" value={card.message} onChange={(e) => setCard({ ...card, message: e.target.value })} />
            <button>Preview card</button>
          </form>
          <div dangerouslySetInnerHTML={{ __html: cardHtml }} />
        </div>
      </div>
    </main>
  );
}
