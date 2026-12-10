
import chromadb
import requests

# Configuration
OLLAMA_URL = "http://localhost:11434/api/embeddings"
MODEL = "bge-m3"

# Connexion à ChromaDB
client = chromadb.PersistentClient(
    path="./chroma_data"
)

collection = client.get_collection(
    name="superdocs"
)


# Transformer une question en embedding
def get_embedding(text):

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": text
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["embedding"]


# Recherche sémantique
def search_documents(question, number_results=3):

    # 1. Embedding de la question
    question_embedding = get_embedding(question)

    # 2. Recherche dans ChromaDB
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=min(number_results, collection.count())
    )

    # 3. Affichage des résultats
    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for i, document in enumerate(documents):

        print(f"\n--- Résultat {i + 1} ---")

        print("Texte :", document)
        print("Source :", metadatas[i]["source"])
        print("Page :", metadatas[i]["page"])
        print("Distance :", round(distances[i], 4))


# Programme principal
if __name__ == "__main__":

    question = input("Pose ta question : ")

    if collection.count() == 0:
        print("Aucun document indexé.")
    else:
        search_documents(question)
