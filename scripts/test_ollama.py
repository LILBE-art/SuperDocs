
import requests

# Adresse de l'API Ollama
URL = "http://localhost:11434/api/generate"

# Question envoyée au modèle
data = {
    "model": "qwen2.5:3b",
    "prompt": "HI.",
    "stream": False
}

# Envoyer la requête HTTP POST
response = requests.post(URL, json=data)

# Vérifier que la requête a réussi
response.raise_for_status()

# Récupérer la réponse JSON
result = response.json()

# Afficher la réponse du LLM
print("\nRéponse de Qwen :")
print(result["response"])
