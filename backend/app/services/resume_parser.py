"""Resume file validation and text extraction for PDF, DOCX, and TXT files."""

from pathlib import Path

from docx import Document
from pypdf import PdfReader

from app.utils.helpers import clean_text

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class ResumeParseError(ValueError):
    """Raised when an uploaded resume cannot be validated or parsed."""


def validate_resume_extension(filename: str) -> str:
    """Verify the file extension is supported and return it normalized."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ResumeParseError(f"Unsupported file type '{ext or 'none'}'. Allowed: {allowed}.")
    return ext


def extract_text_from_file(file_path: str | Path) -> str:
    """Extract clean readable text from a PDF, DOCX, or TXT resume file."""
    path = Path(file_path)
    if not path.exists():
        raise ResumeParseError(f"Resume file not found: {path.name}")

    ext = validate_resume_extension(path.name)

    try:
        if ext == ".pdf":
            reader = PdfReader(str(path))
            pages = [page.extract_text() or "" for page in reader.pages]
            raw_text = "\n\n".join(pages)
        elif ext == ".docx":
            doc = Document(str(path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            # Also collect text inside tables (common in formatted resumes)
            table_lines = []
            for table in doc.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        table_lines.append(" | ".join(cells))
            raw_text = "\n".join(paragraphs + table_lines)
        else:
            raw_text = path.read_text(encoding="utf-8", errors="ignore")
    except ResumeParseError:
        raise
    except Exception as exc:
        raise ResumeParseError(f"Failed to read '{path.name}': {exc}") from exc

    cleaned = clean_text(raw_text)
    if len(cleaned) < 20:
        raise ResumeParseError(
            f"Could not extract enough readable text from '{path.name}'. "
            "Make sure it is not a scanned image-only PDF."
        )
    return cleaned
