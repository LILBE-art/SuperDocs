
import requests
import numpy as np

URL = "http://localhost:11434/api/embeddings"

def get_embedding(text):
    response = requests.post(
        URL,
        json={
            "model": "bge-m3",
            "prompt": text
        }
    )

    response.raise_for_status()
    return np.array(response.json()["embedding"])

# Trois phrases
phrase_a = "données"
phrase_b = "informations"
phrase_c = "valeurs"

# Générer les embeddings
A = get_embedding(phrase_a)
B = get_embedding(phrase_b)
C = get_embedding(phrase_c)

print("Embedding A :\n", A)
print("Embedding B :\n", B)
print("Embedding C :\n", C)

# Calculer la similarité cosinus
def cosine_similarity(a, b):
    return np.dot(a, b) / (
        np.linalg.norm(a) * np.linalg.norm(b)
    )

print("A / B :", cosine_similarity(A, B))
print("A / C :", cosine_similarity(A, C))
print("B / C :", cosine_similarity(B, C))

