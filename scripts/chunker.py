
def split_text(text, chunk_size=500, overlap=100):
    """
    Découpe un texte en chunks de mots.

    chunk_size : nombre maximal de mots par chunk
    overlap : nombre de mots répétés entre deux chunks
    """

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


# Exemple de test
text = """
Python est un langage de programmation.
Il est utilisé en intelligence artificielle.
Il permet de développer des applications web.
Les développeurs utilisent aussi Python pour analyser des données.
"""

chunks = split_text(text, chunk_size=15, overlap=5)

for i, chunk in enumerate(chunks):
    print(f"\n--- CHUNK {i + 1} ---")
    print(chunk)
