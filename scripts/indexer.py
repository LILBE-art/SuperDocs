
import pymupdf
import chromadb
import requests
from pathlib import Path

# ==================================
# CONFIGURATION
# ==================================

PDF_FOLDER = Path("documents")
CHROMA_PATH = "./chroma_data"

OLLAMA_URL = "http://localhost:11434/api/embeddings"
EMBEDDING_MODEL = "bge-m3"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 100


# ==================================
# 1. EXTRACTION PDF
# ==================================
# Pages à ignorer (numérotation à partir de 1)
IGNORED_PAGES = {1, 2, 3}

def extract_pdf(pdf_path):

    document = pymupdf.open(pdf_path)

    pages = []

    for page_number, page in enumerate(document, start=1):

        # Ignorer les pages de garde et le sommaire
        if page_number in IGNORED_PAGES:
            print(f"Page {page_number} ignorée.")
            continue

        text = page.get_text().strip()

        if text:
            pages.append({
                "page": page_number,
                "text": text
            })

    document.close()

    return pages



# ==================================
# 2. CHUNKING
# ==================================

def split_text(text):

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = start + CHUNK_SIZE

        chunk = " ".join(words[start:end])

        chunks.append(chunk)

        start += CHUNK_SIZE - CHUNK_OVERLAP

    return chunks


# ==================================
# 3. EMBEDDINGS
# ==================================

def get_embedding(text):

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": EMBEDDING_MODEL,
            "prompt": text
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["embedding"]


# ==================================
# 4. INITIALISATION CHROMADB
# ==================================

client = chromadb.PersistentClient(
    path=CHROMA_PATH
)

collection = client.get_or_create_collection(
    name="superdocs",
    metadata={"hnsw:space": "cosine"}
)


# ==================================
# 5. INDEXATION DU PDF
# ==================================

def index_pdf(pdf_path):

    print(f"\nTraitement : {pdf_path.name}")
    collection.delete(
    where={"source": pdf_path.name}
    )
    pages = extract_pdf(pdf_path)

    all_chunks = []

    for page in pages:

        page_chunks = split_text(page["text"])

        for chunk in page_chunks:

            all_chunks.append({
                "text": chunk,
                "page": page["page"],
                "source": pdf_path.name
            })

    print(f"Nombre de chunks : {len(all_chunks)}")

    if not all_chunks:
        print("Aucun texte extrait.")
        return

    # Génération des embeddings
    embeddings = []

    for i, chunk in enumerate(all_chunks):

        print(f"Embedding {i + 1}/{len(all_chunks)}")

        embedding = get_embedding(chunk["text"])

        embeddings.append(embedding)

    # Identifiants uniques pour chaque document
    ids = [
        f"{pdf_path.name}_chunk_{i}"
        for i in range(len(all_chunks))
    ]

    documents = [
        chunk["text"]
        for chunk in all_chunks
    ]

    metadatas = [
        {
            "source": chunk["source"],
            "page": chunk["page"]
        }
        for chunk in all_chunks
    ]

    # Enregistrement dans ChromaDB
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print(f"Indexation terminée : {pdf_path.name}")


# ==================================
# 6. TRAITEMENT DE TOUS LES PDF
# ==================================

def main():

    pdf_files = list(PDF_FOLDER.glob("*.pdf"))

    if not pdf_files:
        print("Aucun PDF trouvé dans documents/")
        return

    for pdf_path in pdf_files:
        index_pdf(pdf_path)

    print("\nIndexation terminée !")
    print("Nombre total de chunks :", collection.count())


if __name__ == "__main__":
    main()
