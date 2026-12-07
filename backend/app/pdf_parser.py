from pathlib import Path
import pymupdf
from app.hashing import sha256_bytes
from app.schemas import Document, DocumentPage


def normalize(text):
    return ' '.join(text.split())


def parse_pdf(path, **metadata):
    raw = Path(path).read_bytes()
    if len(raw) > 20*1024*1024:
        raise ValueError('PDF exceeds 20 MB')
    with pymupdf.open(stream=raw, filetype='pdf') as pdf:
        if pdf.needs_pass or len(pdf) > 100:
            raise ValueError('Encrypted PDFs and PDFs over 100 pages are unsupported')
        pages = []
        for i, page in enumerate(pdf):
            blocks = []
            previous = None
            for b in page.get_text('blocks', sort=True):
                if b[6] != 0:
                    continue
                # Some producers emit each wrapped line as a separate text block.
                # Rejoin only spatially adjacent lines; retain paragraph gaps.
                if previous and abs(b[0]-previous[0]) < 2 and 0 <= b[1]-previous[3] < 8:
                    blocks[-1] += '\n'+b[4].strip()
                else:
                    blocks.append(b[4].strip())
                previous = b
            pages.append(DocumentPage(page_number=i+1, text='\n\n'.join(blocks)))
    if not any(p.text.strip() for p in pages):
        raise ValueError('PDF has no text layer. OCR is required before discovery.')
    return Document(filename=Path(path).name, sha256=sha256_bytes(raw), pages=pages, **metadata)
