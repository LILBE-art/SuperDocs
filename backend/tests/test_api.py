"""Bout en bout : PyMuPDF, ChromaDB et API réels ; seul Ollama est simulé."""
import os, tempfile
tmp = tempfile.mkdtemp()
os.environ.update(DATABASE_URL=os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp}/t.db"),
                  CHROMA_PATH=f"{tmp}/chroma", UPLOAD_DIR=f"{tmp}/up")
import pymupdf, requests
from fastapi.testclient import TestClient
from app import rag
from app.main import app

class Reply:
    def __init__(self, data): self.data = data
    def raise_for_status(self): pass
    def json(self): return self.data

def fake_ollama(url, json, **_):
    if url.endswith("/api/embed"): return Reply({"embeddings": [[1.0, 0.0] for _ in json["input"]]})
    return Reply({"message": {"content": "Python est un langage."}})

def make_pdf():
    pdf = pymupdf.open()
    for text in ["Mon cours", "Sommaire\nIntro ........ 3", "Python est un langage."]:
        pdf.new_page().insert_text((72, 72), text)
    return pdf.tobytes()

def test_flow(monkeypatch):
    monkeypatch.setattr(rag.requests, "post", fake_ollama)
    c = TestClient(app)
    assert c.post("/api/documents", files={"files": ("a.txt", b"non")}).status_code == 400
    assert c.post("/api/documents", files={"files": ("cours.pdf", make_pdf())}).status_code == 202
    doc = c.get("/api/documents").json()[0]
    assert (doc["status"], doc["pages"], doc["chunks"]) == ("ready", 3, 1), doc
    r = c.post("/api/chat", json={"question": "Python ?"}).json()
    assert r["sources"] == [{"source": "cours.pdf", "page": 3}]
    assert len(c.get(f"/api/conversations/{r['conversation']}").json()) == 2
    assert c.get(f"/api/documents/{doc['id']}/file").status_code == 200
    assert c.post(f"/api/documents/{doc['id']}/reindex").status_code == 202
    assert rag.collection().count() == 1
    def down(*a, **k): raise requests.ConnectionError()
    monkeypatch.setattr(rag.requests, "post", down)
    assert c.post("/api/chat", json={"question": "?"}).status_code == 503
    assert c.delete(f"/api/documents/{doc['id']}").status_code == 204
    assert rag.collection().count() == 0

def test_split():
    assert len(rag.split_text("a " * 500)) == 1
    assert len(rag.split_text("a " * 900)) == 2
