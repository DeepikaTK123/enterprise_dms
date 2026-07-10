def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    if not text or not text.strip():
        return []
    text = text.strip()
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = end - overlap
    return chunks


def extract_text_for_ocr(content: bytes, mime_type: str) -> str:
    if mime_type == "text/plain":
        return content.decode("utf-8", errors="ignore")
    if mime_type == "application/pdf":
        try:
            import io

            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            pass
    try:
        import io

        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(content))
        return pytesseract.image_to_string(image)
    except Exception:
        return ""
