# SuperDocs — assistant documentaire local (RAG)

Posez des questions en français sur vos PDF et obtenez des réponses accompagnées des fichiers et pages consultés. Les modèles tournent en local avec Ollama, sans clé API payante.

## Aperçu
![Interface de SuperDocs](docs/interface.png)

## Fonctionnalités
- Import de plusieurs PDF, indexation en arrière-plan
- Filtrage heuristique des pages de garde et sommaires
- Recherche sémantique avec seuil de pertinence
- Réponses générées à partir des passages retrouvés, avec leurs pages
- Consultation, suppression et réindexation des documents
- Historique des conversations, interface responsive

## Architecture
```mermaid
flowchart LR
  UI[React + Vite] --> API[FastAPI]
  API --> PG[(PostgreSQL : documents, messages)]
  API --> EX[PyMuPDF : extraction, chunks]
  EX --> EMB[BGE-M3]
  EMB --> VDB[(ChromaDB)]
  API --> VDB
  API --> LLM[Qwen 2.5 3B via Ollama]
```

## Choix techniques
| Choix | Raison |
|---|---|
| Chunks de 500 mots, recouvrement de 100, par page | Conserver du contexte et un numéro de page exact |
| Sources tirées des passages retrouvés | La liste affichée ne dépend pas du texte généré |
| ChromaDB embarqué | Simple à déployer pour un usage local |
| Identifiant unique par document | Deux fichiers de même nom ne s'écrasent pas |

## Démarrage
Prérequis : Docker avec Compose, plusieurs Go libres.

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull bge-m3
```
Interface : http://localhost:5173. Sur processeur seul, les réponses peuvent être lentes.

## Tests
```bash
docker compose exec backend python -m pytest
```
Les tests couvrent le parcours import → indexation → question → suppression. PyMuPDF et ChromaDB sont réels, Ollama est simulé : ils ne mesurent pas la qualité des réponses.

## Évaluation de la recherche
1. Importer vos PDF.
2. Écrire environ 20 questions dans `backend/eval/questions.json` (nom du fichier et page attendue, numérotée comme dans le lecteur PDF).
3. Lancer :
```bash
docker compose up -d --build backend
docker compose exec backend python evaluate.py
```
Le script affiche la part des questions dont la page est retrouvée et le MRR (qualité du classement). Il évalue la recherche, pas la rédaction des réponses.

## Structure
```
backend/app/rag.py    pipeline RAG
backend/app/main.py   API REST et modèles SQL
backend/tests/        tests
backend/eval/         évaluation de la recherche
frontend/src/         interface React
scripts/              prototypes d'exploration (hors application)
```

## Limites et pistes d'amélioration
- [ ] Publier les résultats de l'évaluation
- [ ] Recherche hybride et reranker
- [ ] OCR pour les PDF scannés
- [ ] Authentification (usage local uniquement pour l'instant)
- [ ] Migrations SQL et reprise des indexations interrompues
- [ ] Prise en compte de l'historique dans la recherche

## Auteur
**Bilal Chaoui**, élève ingénieur en informatique à Sup Galilée (diplôme 2027).
À la recherche d'un stage de fin d'études de 6 mois en data à partir de mars 2027.

Projet développé avec l'assistance d'une IA.
