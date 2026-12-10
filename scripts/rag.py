
import requests
import chromadb

# =====================================
# CONFIGURATION
# =====================================

OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "bge-m3"
LLM_MODEL = "qwen2.5:3b"

# Connexion à ChromaDB
client = chromadb.PersistentClient(
    path="./chroma_data"
)

collection = client.get_collection(
    name="superdocs"
)


# =====================================
# 1. GENERER UN EMBEDDING
# =====================================

def get_embedding(text):

    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={
            "model": EMBEDDING_MODEL,
            "prompt": text
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["embedding"]


# =====================================
# 2. RECHERCHER LES PASSAGES
# =====================================

def retrieve_context(question, number_results=3):

    if collection.count() == 0:
        return []

    question_embedding = get_embedding(question)

    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=min(number_results, collection.count())
    )

    passages = []

    for i, document in enumerate(results["documents"][0]):

        passages.append({
            "text": document,
            "source": results["metadatas"][0][i]["source"],
            "page": results["metadatas"][0][i]["page"],
            "distance": results["distances"][0][i]
        })

    return passages


# =====================================
# 3. CONSTRUIRE LE CONTEXTE
# =====================================

def build_context(passages):

    context = ""

    for i, passage in enumerate(passages):

        context += f"""
[Source {i + 1}]
Document : {passage['source']}
Page : {passage['page']}

Contenu :
{passage['text']}

"""

    return context


# =====================================
# 4. INTERROGER QWEN
# =====================================

def generate_answer(question, context):

    prompt = f"""
Tu es SuperDocs, un assistant spécialisé dans
l'analyse de documents PDF.

Règles :
- Réponds en français.
- Utilise uniquement les informations du contexte.
- Ne fabrique aucune information.
- Si le contexte ne contient pas la réponse,
  indique clairement que tu ne trouves pas l'information.
- Cite le nom du document et la page utilisée.

CONTEXTE :
{context}

QUESTION :
{question}

RÉPONSE :
"""

    response = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": LLM_MODEL,
            "prompt": prompt,
            "stream": False
        },
        timeout=300
    )

    response.raise_for_status()

    return response.json()["response"]


# =====================================
# 5. PIPELINE RAG COMPLET
# =====================================

def ask_question(question):

    print("\nRecherche des passages pertinents...")

    passages = retrieve_context(question)

    if not passages:
        return "Aucun document n'est disponible."

    context = build_context(passages)

    print("Génération de la réponse avec Qwen...\n")

    answer = generate_answer(question, context)

    return answer


# =====================================
# 6. EXECUTION
# =====================================

if __name__ == "__main__":

    print("================================")
    print("       SUPERDOCS - RAG")
    print("================================")

    while True:

        question = input("\nPose ta question (ou 'exit') : ")

        if question.lower() in ["exit", "quit", "q"]:
            print("Au revoir !")
            break

        if not question.strip():
            continue

        try:
            answer = ask_question(question)
            print("\nSUPERDOCS :\n")
            print(answer)

        except requests.RequestException as error:
            print("Erreur Ollama :", error)

        except Exception as error:
            print("Erreur :", error)
