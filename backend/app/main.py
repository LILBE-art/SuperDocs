import os, uuid, requests
from pathlib import Path
from fastapi import FastAPI, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Text, JSON, ForeignKey, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from . import rag

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///./superdocs.db"))
UPLOADS = Path(os.getenv("UPLOAD_DIR", "./uploads"))
MAX_BYTES = int(os.getenv("MAX_UPLOAD_MB", "50")) * 1024 * 1024

class Base(DeclarativeBase): pass
class Document(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default="indexing")
    pages: Mapped[int] = mapped_column(default=0)
    chunks: Mapped[int] = mapped_column(default=0)
    error: Mapped[str] = mapped_column(Text, default="")
class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation: Mapped[str] = mapped_column(String(32), index=True)
    role: Mapped[str] = mapped_column(String(10))
    content: Mapped[str] = mapped_column(Text)
    sources: Mapped[list] = mapped_column(JSON, default=list)

UPLOADS.mkdir(parents=True, exist_ok=True)
Base.metadata.create_all(engine)
app = FastAPI(title="SuperDocs")

def row(o): return {c.name: getattr(o, c.name) for c in o.__table__.columns}
def file_of(doc_id): return UPLOADS / f"{doc_id}.pdf"

def find(db, doc_id):
    doc = db.get(Document, doc_id)
    if not doc: raise HTTPException(404, "Document introuvable")
    return doc

def run_index(doc_id):
    with Session(engine) as db:
        doc = db.get(Document, doc_id)
        try:
            doc.pages, doc.chunks = rag.index(doc.id, doc.name, file_of(doc.id))
            doc.status, doc.error = "ready", ""
        except Exception as e:
            doc.status, doc.error = "error", str(e)[:500]
        db.commit()

@app.get("/api/documents")
def documents():
    with Session(engine) as db:
        return [row(d) for d in db.scalars(select(Document).order_by(Document.name))]

@app.post("/api/documents", status_code=202)
def upload(files: list[UploadFile], tasks: BackgroundTasks):
    # Tout valider avant d'écrire, pour éviter un import partiel.
    batch = [(Path(f.filename or "document.pdf").name[:255], f.file.read(MAX_BYTES + 1)) for f in files]
    for name, data in batch:
        if len(data) > MAX_BYTES: raise HTTPException(413, f"{name} est trop volumineux")
        if not data.startswith(b"%PDF"): raise HTTPException(400, f"{name} n'est pas un PDF")
    with Session(engine) as db:
        for name, data in batch:
            doc_id = uuid.uuid4().hex
            file_of(doc_id).write_bytes(data)
            db.add(Document(id=doc_id, name=name))
            tasks.add_task(run_index, doc_id)
        db.commit()
    return {"count": len(batch)}

@app.get("/api/documents/{doc_id}/file")
def view(doc_id: str):
    with Session(engine) as db:
        name = find(db, doc_id).name
    return FileResponse(file_of(doc_id), media_type="application/pdf", filename=name,
                        content_disposition_type="inline")

@app.post("/api/documents/{doc_id}/reindex", status_code=202)
def reindex(doc_id: str, tasks: BackgroundTasks):
    with Session(engine) as db:
        find(db, doc_id).status = "indexing"
        db.commit()
    tasks.add_task(run_index, doc_id)
    return {"ok": True}

@app.delete("/api/documents/{doc_id}", status_code=204)
def delete(doc_id: str):
    with Session(engine) as db:
        doc = find(db, doc_id)
        if doc.status == "indexing": raise HTTPException(409, "Indexation en cours, réessayez ensuite")
        rag.collection().delete(where={"doc_id": doc_id})
        file_of(doc_id).unlink(missing_ok=True)
        db.delete(doc); db.commit()

class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation: str | None = Field(None, max_length=32)

@app.post("/api/chat")
def chat(q: Question):
    conv = q.conversation or uuid.uuid4().hex
    with Session(engine) as db:
        past = db.scalars(select(Message).where(Message.conversation == conv).order_by(Message.id)).all()
        try:
            text, sources = rag.answer(q.question, [{"role": m.role, "content": m.content} for m in past[-4:]])
        except requests.RequestException:
            raise HTTPException(503, "Ollama est indisponible ou le modèle n'est pas téléchargé")
        db.add(Message(conversation=conv, role="user", content=q.question))
        db.add(Message(conversation=conv, role="assistant", content=text, sources=sources))
        db.commit()
    return {"conversation": conv, "answer": text, "sources": sources}

@app.get("/api/conversations")
def conversations():
    with Session(engine) as db:
        titles = {}
        for m in db.scalars(select(Message).order_by(Message.id)):
            titles.setdefault(m.conversation, m.content[:60])
    return [{"id": i, "title": t} for i, t in reversed(titles.items())]

@app.get("/api/conversations/{conv}")
def messages(conv: str):
    with Session(engine) as db:
        return [row(m) for m in db.scalars(select(Message).where(Message.conversation == conv).order_by(Message.id))]
