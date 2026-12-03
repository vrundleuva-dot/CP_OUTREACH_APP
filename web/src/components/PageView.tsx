import { useState } from "react";
import { dataSources, runDataSource } from "../generated/dataSources";
import { pages } from "../generated/pages";

/** Renders one page of the app: its identity and every data source it owns. */
export default function PageView({ pageId }: { pageId: string }) {
  const page = pages.find((p) => p.id === pageId);
  const mine = dataSources.filter((d) => page?.dataSourceIds.includes(d.id));
  if (!page) return <p className="empty">Unknown page.</p>;

  return (
    <article>
      <header>
        <h2>{page.name}</h2>
        <p className="meta">
          route <code>{page.route}</code> · page id <code>{page.id}</code>
          {page.componentType ? <> · {page.componentType}</> : null}
        </p>
      </header>
      <h3>Data sources ({mine.length})</h3>
      {mine.length === 0 ? (
        <p className="empty">This page owns no data sources.</p>
      ) : (
        <ul className="dslist">
          {mine.map((d) => (
            <DataSourceRow key={d.id} id={d.id} />
          ))}
        </ul>
      )}
    </article>
  );
}

function DataSourceRow({ id }: { id: string }) {
  const meta = dataSources.find((d) => d.id === id)!;
  const [state, setState] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [result, setResult] = useState<string>("");

  async function run() {
    setState("loading");
    try {
      const rows = await runDataSource(meta.id);
      setResult(JSON.stringify(rows, null, 2).slice(0, 4000));
      setState("done");
    } catch (err) {
      setResult(err instanceof Error ? err.message : String(err));
      setState("error");
    }
  }

  return (
    <li>
      <div className="dshead">
        <strong>{meta.name}</strong>
        <span className={`tag tag-${meta.kind}`}>{meta.kind}</span>
        {meta.objectType ? <code>{meta.objectType}</code> : null}
        {meta.automationId ? <code>automation {meta.automationId}</code> : null}
        <button onClick={run} disabled={state === "loading"}>
          {state === "loading" ? "running…" : "run"}
        </button>
      </div>
      {state === "done" || state === "error" ? (
        <pre className={state === "error" ? "err" : ""}>{result}</pre>
      ) : null}
    </li>
  );
}
