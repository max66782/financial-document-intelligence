
from pathlib import Path

import pymupdf


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from a digital PDF.

    Returns:
        Extracted text with page boundaries preserved.

    Raises:
        FileNotFoundError: If the PDF does not exist.
        ValueError: If the PDF is invalid or contains no extractable text.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    try:
        with pymupdf.open(path) as document:
            if document.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported.")

            page_texts = []

            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text").strip()

                if text:
                    page_texts.append(
                        f"--- Page {page_number} ---\n{text}"
                    )

            extracted_text = "\n\n".join(page_texts)

            if not extracted_text:
                raise ValueError(
                    "No extractable text found. "
                    "The PDF may be scanned or image-based."
                )

            return extracted_text

    except (FileNotFoundError, ValueError):
        raise

    except Exception as exc:
        raise ValueError(
            f"Unable to read PDF: {exc}"
        ) from exc
