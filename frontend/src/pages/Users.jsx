import { useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import { ErrorBox, PageHeader, formatTime, useLoad } from "../components";

export default function Users() {
  const { session } = useAuth();
  const { data, error, reload } = useLoad(() => api("/api/users"), []);
  const [form, setForm] = useState({ username: "", password: "", role: "ANALYST" });
  const [message, setMessage] = useState("");
  const [actionError, setActionError] = useState("");

  async function create(event) {
    event.preventDefault();
    setActionError("");
    setMessage("");
    try {
      const user = await api("/api/users", { method: "POST", json: form });
      setMessage(`Created ${user.username} (${user.role}).`);
      setForm({ username: "", password: "", role: "ANALYST" });
      reload();
    } catch (err) {
      setActionError(err.message);
    }
  }

  async function update(user, body) {
    setActionError("");
    try {
      await api(`/api/users/${user.id}`, { method: "PATCH", json: body });
      reload();
    } catch (err) {
      setActionError(err.message);
    }
  }

  return (
    <>
      <PageHeader title="Users" subtitle="Administrators manage accounts and rules; analysts upload logs and triage alerts." />
      <ErrorBox error={error || actionError} />
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card overflow-x-auto lg:col-span-2">
          <table className="w-full min-w-[560px]">
            <thead>
              <tr>
                <th className="table-head">Username</th>
                <th className="table-head">Role</th>
                <th className="table-head">Status</th>
                <th className="table-head">Created</th>
                <th className="table-head" />
              </tr>
            </thead>
            <tbody>
              {data?.map((user) => (
                <tr key={user.id}>
                  <td className="table-cell font-medium">{user.username}</td>
                  <td className="table-cell text-xs">{user.role}</td>
                  <td className="table-cell text-xs">{user.is_active ? "Active" : "Disabled"}</td>
                  <td className="table-cell text-xs text-slate-500">{formatTime(user.created_at)}</td>
                  <td className="table-cell text-right">
                    {user.username !== session.username && (
                      <button className={user.is_active ? "btn-danger" : "btn-secondary"}
                              onClick={() => update(user, { is_active: !user.is_active })}>
                        {user.is_active ? "Disable" : "Enable"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <form onSubmit={create} className="card p-5">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Add user</h2>
          {message && <p className="mb-3 text-sm text-emerald-700">{message}</p>}
          <label className="label" htmlFor="nu">Username</label>
          <input id="nu" className="input mb-3" required pattern="[A-Za-z0-9_.\-]{3,64}" title="3–64 letters, digits, _ . -"
                 value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
          <label className="label" htmlFor="np">Password (8+ characters)</label>
          <input id="np" type="password" className="input mb-3" required minLength={8} maxLength={72} autoComplete="new-password"
                 value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          <label className="label" htmlFor="nr">Role</label>
          <select id="nr" className="input mb-5" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
            <option value="ANALYST">Analyst</option>
            <option value="ADMIN">Administrator</option>
          </select>
          <button className="btn-primary w-full">Create user</button>
        </form>
      </div>
    </>
  );
}
