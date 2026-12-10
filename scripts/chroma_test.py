
import requests
import chromadb

# 1. Connexion à Ollama
OLLAMA_URL = "http://localhost:11434/api/embeddings"

# 2. Génération des embeddings avec BGE-M3
def get_embedding(text):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "bge-m3",
            "prompt": text
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["embedding"]


# 3. Création d'une base ChromaDB persistante
client = chromadb.PersistentClient(
    path="./chroma_data"
)

# 4. Création ou récupération d'une collection
collection = client.get_or_create_collection(
    name="superdocs",
    metadata={"hnsw:space": "cosine"}
)


# 5. Quelques passages de documents pour tester
documents = [
    "Python est un langage de programmation utilisé en intelligence artificielle.",
    "Une boucle for permet de répéter des instructions en Python.",
    "TCP est un protocole de communication utilisé dans les réseaux informatiques.",
    "Le machine learning permet aux machines d'apprendre à partir de données."
]

ids = ["doc1", "doc2", "doc3", "doc4"]

metadatas = [
    {"source": "cours_python.pdf", "page": 1},
    {"source": "cours_python.pdf", "page": 2},
    {"source": "cours_reseaux.pdf", "page": 1},
    {"source": "cours_ia.pdf", "page": 3}
]


# 6. Transformer les textes en vecteurs
embeddings = [
    get_embedding(document)
    for document in documents
]


# 7. Stocker les textes et leurs vecteurs
collection.upsert(
    ids=ids,
    documents=documents,
    embeddings=embeddings,
    metadatas=metadatas
)

print("Documents enregistrés dans ChromaDB !")


# 8. Poser une question
question = "le machine learning ?"

question_embedding = get_embedding(question)


# 9. Rechercher les passages les plus proches
results = collection.query(
    query_embeddings=[question_embedding],
    n_results=2
)


# 10. Afficher les résultats
print("\nQuestion :", question)
print("\nPassages les plus pertinents :")

for i, document in enumerate(results["documents"][0]):
    print(f"\nRésultat {i + 1}")
    print("Texte :", document)
    print("Distance :", results["distances"][0][i])
    print("Métadonnées :", results["metadatas"][0][i])
