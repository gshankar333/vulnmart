/*
 * Admin console.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 * Access is gated only by <AdminRoute> in the browser (A01). Most of the API calls
 * below are also callable by non-admins or with a forged token (API5 / API2).
 */
import { useEffect, useState } from "react";
import { adminApi, integrationsApi, productsApi, usersApi } from "../api";
import Flash from "../components/Flash";

const pretty = (v) => (typeof v === "string" ? v : JSON.stringify(v, null, 2));

function Output({ value }) {
  return value ? <pre>{pretty(value)}</pre> : null;
}

export default function Admin() {
  const [flash, setFlash] = useState({ message: "", ok: false });
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [host, setHost] = useState("127.0.0.1");
  const [pingOut, setPingOut] = useState("");
  const [imgUrl, setImgUrl] = useState("");
  const [importOut, setImportOut] = useState(null);
  const [yamlText, setYamlText] = useState('maintenance_mode: false\nbanner_text: "Holiday sale!"');
  const [yamlOut, setYamlOut] = useState(null);
  const [shipUrl, setShipUrl] = useState("");

  const errOut = (setter) => (e) => setter(e.data || e.message);

  const loadUsers = () => usersApi.list({ limit: 100 }).then(setUsers).catch((e) => setFlash({ message: e.message }));

  useEffect(() => {
    adminApi.stats().then(setStats).catch(errOut(setStats));
    loadUsers();
    integrationsApi.getShipping().then((d) => setShipUrl(d.provider_url)).catch(() => {});
  }, []);

  const removeUser = async (id) => {
    await usersApi.remove(id);
    loadUsers();
  };

  const ping = (e) => {
    e.preventDefault();
    // [A03] OS command injection: host = "127.0.0.1 & whoami"
    adminApi.ping(host).then((d) => setPingOut(d.stdout + d.stderr)).catch(errOut(setPingOut));
  };

  const importImage = (e) => {
    e.preventDefault();
    // [A10 / API7] SSRF: file:///etc/passwd , http://127.0.0.1:5000/api/internal/health
    productsApi
      .importImage(imgUrl)
      .then((d) => setImportOut({ content_type: d.content_type, size: d.size, preview: d.preview }))
      .catch(errOut(setImportOut));
  };

  const importYaml = (e) => {
    e.preventDefault();
    // [A08] Unsafe YAML deserialisation on the server
    adminApi.importConfig(yamlText).then(setYamlOut).catch(errOut(setYamlOut));
  };

  const saveShipping = (e) => {
    e.preventDefault();
    integrationsApi
      .setShipping(shipUrl)
      .then(() => setFlash({ message: "Saved", ok: true }))
      .catch((err) => setFlash({ message: err.message }));
  };

  return (
    <main>
      <h1>Admin console</h1>
      <Flash {...flash} />

      <div className="card">
        <h2>Stats</h2>
        <Output value={stats || "loading..."} />
      </div>

      <div className="two">
        <div className="card">
          <h2>Users</h2>
          <p className="muted">Export uses the built-in admin API key.</p>
          <a className="btn" href={adminApi.exportUsersUrl()}>Download users.csv</a>
          <table style={{ marginTop: 12 }}>
            <thead><tr><th>id</th><th>username</th><th>email</th><th>role</th><th /></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{u.id}</td>
                  <td>{u.username}</td>
                  <td>{u.email}</td>
                  <td>{u.role}</td>
                  <td><a href="#" onClick={(e) => { e.preventDefault(); removeUser(u.id); }}>delete</a></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h2>Network diagnostics</h2>
          <form className="row" onSubmit={ping}>
            <input style={{ flex: 1 }} value={host} onChange={(e) => setHost(e.target.value)} />
            <button>Ping</button>
          </form>
          <Output value={pingOut} />
        </div>
      </div>

      <div className="two">
        <div className="card">
          <h2>Import product image from URL</h2>
          <form className="row" onSubmit={importImage}>
            <input style={{ flex: 1 }} placeholder="https://example.com/image.png" value={imgUrl} onChange={(e) => setImgUrl(e.target.value)} />
            <button>Fetch</button>
          </form>
          <Output value={importOut} />
        </div>

        <div className="card">
          <h2>Import YAML configuration</h2>
          <form className="stack" onSubmit={importYaml}>
            <textarea rows={5} value={yamlText} onChange={(e) => setYamlText(e.target.value)} />
            <button>Import</button>
          </form>
          <Output value={yamlOut} />
        </div>
      </div>

      <div className="card">
        <h2>Shipping provider integration</h2>
        <form className="row" onSubmit={saveShipping}>
          <input style={{ flex: 1 }} value={shipUrl} onChange={(e) => setShipUrl(e.target.value)} />
          <button>Save</button>
        </form>
      </div>
    </main>
  );
}
