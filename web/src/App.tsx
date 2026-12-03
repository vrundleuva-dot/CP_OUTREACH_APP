import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { appMeta, routedPages } from "./generated/pages";
import PageView from "./components/PageView";
import ObjectsView from "./components/ObjectsView";

export default function App() {
  return (
    <div className="shell">
      <aside className="nav">
        <h1>{appMeta.name}</h1>
        <p className="meta">
          {appMeta.pageCount} pages · {appMeta.dataSourceCount} data sources ·{" "}
          {appMeta.objectCount} objects
        </p>
        <NavLink to="/objects" className="navlink">
          Objects
        </NavLink>
        <hr />
        {routedPages.map((p) => (
          <NavLink key={p.id} to={`/p${p.route}`} className="navlink">
            {p.name}
          </NavLink>
        ))}
      </aside>
      <main className="content">
        <Routes>
          <Route path="/" element={<Navigate to="/objects" replace />} />
          <Route path="/objects" element={<ObjectsView />} />
          {routedPages.map((p) => (
            <Route key={p.id} path={`/p${p.route}`} element={<PageView pageId={p.id} />} />
          ))}
          <Route path="*" element={<p className="empty">No such route.</p>} />
        </Routes>
      </main>
    </div>
  );
}
