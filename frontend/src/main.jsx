import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

async function api(url, options) {
  const r = await fetch("/api" + url, options);
  const data = r.status === 204 ? null : await r.json().catch(() => null);
  if (!r.ok) throw new Error(typeof data?.detail === "string" ? data.detail : "La requête a échoué. Vérifiez le serveur.");
  return data;
}

function App() {
  const [docs, setDocs] = useState([]), [convs, setConvs] = useState([]), [msgs, setMsgs] = useState([]);
  const [conv, setConv] = useState(null), [text, setText] = useState("");
  const [busy, setBusy] = useState(false), [error, setError] = useState("");

  const end = useRef(null);
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [msgs, busy]);
  const ready = docs.filter((d) => d.status === "ready").length;
  // Lien vers la page citée, seulement si le nom désigne un seul document.
  const link = (s) => { const m = docs.filter((d) => d.name === s.source); return m.length === 1 ? `/api/documents/${m[0].id}/file#page=${s.page}` : undefined; };

  const run = async (fn) => { try { setError(""); await fn(); } catch (e) { setError(e.message); } };
  const refresh = () => run(async () => { setDocs(await api("/documents")); setConvs(await api("/conversations")); });
  useEffect(() => { refresh(); }, []);
  // Suivi de l'indexation en arrière-plan.
  useEffect(() => {
    if (!docs.some((d) => d.status === "indexing")) return;
    const t = setTimeout(refresh, 2000);
    return () => clearTimeout(t);
  }, [docs]);

  const upload = (e) => {
    const body = new FormData();
    const files = e.dataTransfer?.files || e.target.files;
    if (!files.length) return;
    [...files].forEach((f) => body.append("files", f));
    if (e.target.value) e.target.value = "";
    run(async () => { await api("/documents", { method: "POST", body }); await refresh(); });
  };
  const act = (url, method) => run(async () => { await api(url, { method }); await refresh(); });
  const open = (id) => run(async () => { setMsgs(await api("/conversations/" + id)); setConv(id); });

  const send = async (e) => {
    e.preventDefault();
    const question = text.trim();
    if (!question || busy) return;
    setBusy(true); setText("");
    setMsgs((m) => [...m, { role: "user", content: question }]);
    await run(async () => {
      try {
        const r = await api("/chat", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question, conversation: conv }) });
        setConv(r.conversation);
        setMsgs((m) => [...m, { role: "assistant", content: r.answer, sources: r.sources }]);
        await refresh();
      } catch (err) { setMsgs((m) => m.slice(0, -1)); setText(question); throw err; }
    });
    setBusy(false);
  };

  return (
    <div className="app" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); upload(e); }}>
      <aside>
        <h1>SuperDocs</h1>
        <label className="upload">Importer ou déposer des PDF<input type="file" accept=".pdf" multiple onChange={upload} /></label>
        <h2>Documents</h2>
        {!docs.length && <p>Importez un PDF pour commencer.</p>}
        {docs.map((d) => (
          <div className={"doc " + d.status} key={d.id}>
            <a href={`/api/documents/${d.id}/file`} target="_blank">{d.name}</a>
            <small>{d.status === "ready" ? `${d.pages} pages` : d.status === "indexing" ? "Indexation…" : d.error}</small>
            <button disabled={d.status === "indexing"} onClick={() => act(`/documents/${d.id}/reindex`, "POST")}>Réindexer</button>
            <button disabled={d.status === "indexing"} onClick={() => confirm(`Supprimer ${d.name} ?`) && act(`/documents/${d.id}`, "DELETE")}>Supprimer</button>
          </div>
        ))}
        <h2>Conversations</h2>
        <button disabled={busy} onClick={() => { setConv(null); setMsgs([]); }}>Nouvelle conversation</button>
        {convs.map((c) => <button className="conv" disabled={busy} key={c.id} onClick={() => open(c.id)}>{c.title}</button>)}
      </aside>
      <main>
        <header><strong>Assistant documentaire</strong><span>{ready} document{ready > 1 ? "s" : ""} prêt{ready > 1 ? "s" : ""}</span></header>
        <section aria-live="polite">
          {!msgs.length && (
            <div className="empty">
              <h2>Interrogez vos documents</h2>
              <p>Chaque réponse indique les pages consultées.</p>
              {["Résume les points principaux.", "Quelles sont les définitions importantes ?", "Quelles sont les conclusions ?"].map((q) => <button key={q} onClick={() => setText(q)}>{q}</button>)}
            </div>
          )}
          {msgs.map((m, i) => (
            <article className={m.role} key={i}>
              {m.content}
              {m.sources?.length > 0 && <footer>Passages consultés : {m.sources.map((s) => <a href={link(s)} target="_blank" key={s.source + s.page}>{s.source}, p. {s.page}</a>)}</footer>}
            </article>
          ))}
          {busy && <p>Recherche et rédaction en cours…</p>}
          <div ref={end} />
        </section>
        {error && <p className="error" role="alert">{error}</p>}
        <form onSubmit={send}>
          <input value={text} maxLength={2000} onChange={(e) => setText(e.target.value)} placeholder="Votre question" aria-label="Votre question" />
          <button disabled={busy}>Envoyer</button>
        </form>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
