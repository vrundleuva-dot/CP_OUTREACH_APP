import { useState } from "react";
import { objectIds } from "../generated/objects";

/** Lists the storage objects the app reads, as generated from their schemas. */
export default function ObjectsView() {
  const entries = Object.entries(objectIds) as [string, string][];
  const [filter, setFilter] = useState("");
  const shown = entries.filter(
    ([k, v]) =>
      k.toLowerCase().includes(filter.toLowerCase()) ||
      v.toLowerCase().includes(filter.toLowerCase()),
  );

  return (
    <article>
      <h2>Objects ({entries.length})</h2>
      <p className="meta">
        Each one has a generated TypeScript interface in{" "}
        <code>src/generated/objects.ts</code> and a Pydantic model in{" "}
        <code>api/app/generated/models.py</code>.
      </p>
      <input
        className="filter"
        placeholder="filter objects…"
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
      />
      <table className="objtable">
        <thead>
          <tr>
            <th>Interface</th>
            <th>Object id</th>
          </tr>
        </thead>
        <tbody>
          {shown.map(([k, v]) => (
            <tr key={v}>
              <td>
                <code>{k.charAt(0).toUpperCase() + k.slice(1)}</code>
              </td>
              <td>
                <code>{v}</code>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </article>
  );
}
