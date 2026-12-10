
import pymupdf
from pathlib import Path

# Chemin du document PDF
PDF_PATH = Path("documents/cours.pdf")


def extract_pdf(path):
    if not path.exists():
        raise FileNotFoundError(f"PDF introuvable : {path}")

    document = pymupdf.open(path)

    pages = []

    for page_number, page in enumerate(document, start=1):
        text = page.get_text()

        pages.append({
            "page": page_number,
            "text": text
        })

    document.close()

    return pages


# Extraction
pages = extract_pdf(PDF_PATH)

# Affichage
for page in pages:
    print(f"\n--- PAGE {page['page']} ---")
    print(page["text"])

print(f"\nNombre de pages extraites : {len(pages)}")
