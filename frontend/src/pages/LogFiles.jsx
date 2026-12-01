import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { Empty, ErrorBox, PageHeader, formatTime, useLoad } from "../components";

function size(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

export default function LogFiles() {
  const { isAdmin } = useAuth();
  const { data, error, loading, reload } = useLoad(() => api("/api/logs"), []);
  const [actionError, setActionError] = useState("");

  async function remove(file) {
    if (!window.confirm(`Delete ${file.filename}, its ${file.parsed_count} events and ${file.alert_count} alerts?`)) return;
    try {
      await api(`/api/logs/${file.id}`, { method: "DELETE" });
      reload();
    } catch (err) {
      setActionError(err.message);
    }
  }

  return (
    <>
      <PageHeader title="Log files" subtitle="Uploaded files with parsing and detection results."
                  actions={<Link className="btn-primary" to="/upload">Upload logs</Link>} />
      <ErrorBox error={error || actionError} />
      <div className="card overflow-x-auto">
        <table className="w-full min-w-[820px]">
          <thead>
            <tr>
              <th className="table-head">File</th>
              <th className="table-head">Format</th>
              <th className="table-head">Size</th>
              <th className="table-head">Normalized</th>
              <th className="table-head">Rejected</th>
              <th className="table-head">Alerts</th>
              <th className="table-head">Uploaded</th>
              {isAdmin && <th className="table-head" />}
            </tr>
          </thead>
          <tbody>
            {data?.map((f) => (
              <tr key={f.id} className="hover:bg-slate-50">
                <td className="table-cell">
                  <Link to={`/events?log_file_id=${f.id}`} className="font-medium hover:text-sky-700 hover:underline">{f.filename}</Link>
                  <div className="text-xs text-slate-500">#{f.id}</div>
                </td>
                <td className="table-cell font-mono text-xs">{f.log_format}</td>
                <td className="table-cell text-xs">{size(f.size_bytes)}</td>
                <td className="table-cell tabular-nums">{f.parsed_count.toLocaleString()}</td>
                <td className="table-cell tabular-nums">{f.rejected_count}</td>
                <td className="table-cell tabular-nums">
                  <Link to={`/alerts?log_file_id=${f.id}`} className="text-sky-700 hover:underline">{f.alert_count}</Link>
                </td>
                <td className="table-cell whitespace-nowrap text-xs text-slate-500">
                  {formatTime(f.uploaded_at)}<div>by {f.uploaded_by}</div>
                </td>
                {isAdmin && (
                  <td className="table-cell text-right">
                    <button className="btn-danger" onClick={() => remove(f)}>Delete</button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && data?.length === 0 && <Empty>No files uploaded yet.</Empty>}
      </div>
    </>
  );
}
