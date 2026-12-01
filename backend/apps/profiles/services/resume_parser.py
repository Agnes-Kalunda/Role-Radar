import io

from docx import Document
from pypdf import PdfReader


MAX_EXTRACTED_CHARACTERS = 25000


def extract_resume_text(uploaded_file):

    filename = uploaded_file.name.lower()

    uploaded_file.seek(0)
    file_bytes = uploaded_file.read()
    uploaded_file.seek(0)

    if filename.endswith(".pdf"):

        if not file_bytes.startswith(b"%PDF"):
            raise ValueError("The uploaded PDF file is invalid.")

        reader = PdfReader(io.BytesIO(file_bytes))

        if reader.is_encrypted:
            raise ValueError(
                "Password-protected PDFs are not supported yet."
            )

        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    elif filename.endswith(".docx"):

        if not file_bytes.startswith(b"PK"):
            raise ValueError("The uploaded DOCX file is invalid.")

        document = Document(io.BytesIO(file_bytes))

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        table_text = []

        for table in document.tables:
            for row in table.rows:
                table_text.append(
                    " | ".join(cell.text for cell in row.cells)
                )

        text = "\n".join(paragraphs + table_text)

    else:
        raise ValueError("Only PDF and DOCX files are supported.")

    text = text.strip()

    if not text:
        raise ValueError(
            "No readable text was found. The CV may be scanned "
            "or image-based. OCR support will be added separately."
        )

    return text[:MAX_EXTRACTED_CHARACTERS]
