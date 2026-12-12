"""One local, teacher-selected PDF. Passages always reference original PDF page numbers."""
import io
import json
import math
import re
import unicodedata
from collections import Counter

from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject

from . import school_store

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 80
MAX_TEXT = 350_000
MAX_PASSAGES = 3_000
PASSAGE_LENGTH = 650
_META = "title, revision, page_count, passage_count"
_CREATE = """CREATE TABLE IF NOT EXISTS active_textbook (
    id INTEGER PRIMARY KEY CHECK (id = 1), title TEXT NOT NULL, revision INTEGER NOT NULL,
    page_count INTEGER NOT NULL, passage_count INTEGER NOT NULL,
    passages TEXT NOT NULL, pdf BLOB NOT NULL
)"""


class TextbookError(ValueError):
    """The uploaded document cannot be used as a searchable chapter."""


def _page_passages(raw, number, furniture):
    # PDF extractors often represent both soft line wraps and headings with a newline.
    lines = raw.splitlines()
    body = []
    for index, line in enumerate(lines):
        line = line.strip()
        if line in furniture or re.fullmatch(r"(?:page\s+)?\d+(?:\s+(?:of|/)\s*\d+)?", line, re.I):
            continue
        following = lines[index + 1].strip() if index + 1 < len(lines) else ""
        heading = (0 < len(line) <= 54 and line[0].isupper() and line[-1] not in ".!?:;,"
                   and bool(following) and following[0].isupper())
        if heading:
            body.append("")
            continue
        body.append(line)
    for paragraph in re.split(r"\n\s*\n", "\n".join(body)):
        text = " ".join(paragraph.split())
        while len(text) > PASSAGE_LENGTH:
            cut = text.rfind(" ", 1, PASSAGE_LENGTH + 1)
            cut = PASSAGE_LENGTH if cut < 1 else cut
            yield {"page": number, "text": text[:cut]}
            text = text[cut:].lstrip()
        if text:
            yield {"page": number, "text": text}


def _ensure_passive(reader):
    """Check the reachable PDF object graph without decoding image/file streams."""
    pending = [reader.root_object]
    visited = set()
    nodes = 0
    forbidden_keys = {"/OpenAction", "/AA", "/JS", "/JavaScript", "/EmbeddedFiles",
                      "/EF", "/AF", "/RichMediaContent", "/XFA"}
    forbidden_actions = {"/JavaScript", "/Launch", "/SubmitForm", "/ImportData", "/Rendition",
                         "/RichMediaExecute", "/GoToE", "/GoToR", "/Movie", "/Sound"}
    for_error = "Choose a plain chapter PDF without automatic actions, multimedia or file attachments."
    while pending:
        node = pending.pop()
        if isinstance(node, IndirectObject):
            identity = (node.idnum, node.generation)
            if identity in visited:
                continue
            visited.add(identity)
            node = node.get_object()
        if not isinstance(node, (DictionaryObject, ArrayObject)):
            continue
        nodes += 1
        if nodes > 30_000:
            raise TextbookError("This PDF is too complex. Export a simpler chapter.")
        if isinstance(node, DictionaryObject):
            if (forbidden_keys.intersection(node) or str(node.get("/S", "")) in forbidden_actions
                    or str(node.get("/Subtype", "")) in {"/FileAttachment", "/RichMedia", "/Movie", "/Sound"}):
                raise TextbookError(for_error)
            pending.extend(node.values())
        else:
            pending.extend(node)


def _extract(document):
    if not document or len(document) > MAX_BYTES:
        raise TextbookError("Choose a PDF between 1 byte and 5 MiB.")
    if not document.startswith(b"%PDF-"):
        raise TextbookError("The selected file is not a PDF.")
    try:
        reader = PdfReader(io.BytesIO(document), strict=True)
        if reader.is_encrypted:
            raise TextbookError("Upload a PDF without password protection.")
        _ensure_passive(reader)
        page_tree = reader.root_object["/Pages"]
        if page_tree.get("/Count", 0) > MAX_PAGES:
            raise TextbookError(f"Select a chapter with at most {MAX_PAGES} pages.")
        count = len(reader.pages)
        if not 1 <= count <= MAX_PAGES:
            raise TextbookError(f"Select a chapter with 1 to {MAX_PAGES} pages.")
        text_length = 0
        pages = []
        edge_counts = Counter()
        for page in reader.pages:
            raw = page.extract_text() or ""
            text_length += len(raw)
            if text_length > MAX_TEXT:
                raise TextbookError("This PDF contains too much text. Upload a shorter chapter.")
            pages.append(raw)
            lines = [s.strip() for s in raw.splitlines() if s.strip()]
            if len(lines) >= 4:
                edge_counts.update(set(lines[:1] + lines[-2:]))
        furniture = {line for line, n in edge_counts.items() if n >= max(2, math.ceil(count * 0.5))}
        passages = []
        for number, raw in enumerate(pages, start=1):
            passages.extend(_page_passages(raw, number, furniture))
            if len(passages) > MAX_PASSAGES:
                raise TextbookError("This PDF has too many passages. Upload a shorter chapter.")
        # Reject scans that contain only a page number or decorative title.
        readable = any(len(re.findall(r"[^\W\d_]+", p["text"])) >= 5 for p in passages)
        if not readable:
            raise TextbookError("No readable chapter text was found. Use a text-based PDF instead of a scan.")
    except TextbookError:
        raise
    except Exception as exc:
        # Parser and codec failures are not useful to the uploader and can contain file content.
        raise TextbookError("This PDF could not be read. Try a standard, text-based PDF.") from exc
    return count, passages


def upload_chapter(document: bytes, title: str):
    title = " ".join(title.split())
    if not title or len(title) > 160 or any(unicodedata.category(c) == "Cc" for c in title):
        raise TextbookError("Enter a chapter title between 1 and 160 characters.")
    count, passages = _extract(document)
    with school_store.connect() as db:
        db.execute(_CREATE)
        db.execute("""INSERT INTO active_textbook VALUES (1, ?, 1, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET title=excluded.title, revision=active_textbook.revision+1,
            page_count=excluded.page_count, passage_count=excluded.passage_count,
            passages=excluded.passages, pdf=excluded.pdf""",
            (title, count, len(passages), json.dumps(passages, ensure_ascii=False), document))
        return dict(db.execute(f"SELECT {_META} FROM active_textbook WHERE id=1").fetchone())


def current_chapter():
    with school_store.connect() as db:
        db.execute(_CREATE)
        row = db.execute(f"SELECT {_META} FROM active_textbook WHERE id=1").fetchone()
    return dict(row) if row is not None else None


def read_pdf(revision: int):
    with school_store.connect() as db:
        db.execute(_CREATE)
        row = db.execute("SELECT pdf FROM active_textbook WHERE id=1 AND revision=?", (revision,)).fetchone()
    return row["pdf"] if row is not None else None


_STOP_WORDS = frozenset("""
    a an the and or of to on in for from at as by my me your i we our you they it their this that
    these those do does did can could would should is are was were be been being will has have had
    how what why when where which who with about please explain tell give show describe meaning
    chapter textbook book passage section question answer page number example examples use used
    using make makes made help helps according related information more difference between happen
    happens work works मुझे मेरी मेरा यह इस क्या कैसे बताइए है हैं में की का के से और
""".split())
_MARKER = r"\[[A-Z][A-Z ]* REDACTED\]"
_DISCLOSURE = re.compile(
    r"(?:\b(?:my\s+(?:(?:bank\s+)?account(?:\s+(?:number|no\.?))?|name|email(?:\s+address)?|"
    r"phone(?:\s+number)?|school(?:\s+name)?|pickup\s+time|password|address)\s*(?:is|:)?|"
    r"i\s+(?:study|live)\s+at)\s*)?" + _MARKER, flags=re.I)


def _terms(text):
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())
    result = set()
    for word in words:
        if len(word) < 2 or word in _STOP_WORDS:
            continue
        if len(word) >= 5 and word.isascii() and word.endswith("s") and not word.endswith(("ss","us","is")):
            word = word[:-1]
        result.add(word)
    return result


def search_chapter(masked_question: str, limit: int = 3):
    with school_store.connect() as db:
        db.execute(_CREATE)
        # Metadata and passages must be from the same revision, even during an upload.
        row = db.execute(f"SELECT {_META}, passages FROM active_textbook WHERE id=1").fetchone()
    if row is None:
        return {"chapter": None, "passages": []}
    result = {"chapter": {key: row[key] for key in _META.split(", ")}, "passages": []}
    question = _terms(_DISCLOSURE.sub(" ", masked_question))
    if not question or limit < 1:
        return result
    passages = json.loads(row["passages"])
    term_sets = [_terms(p["text"]) for p in passages]
    document_frequency = Counter(term for terms in term_sets for term in terms)
    minimum = math.ceil(0.6 * len(question))
    scores = []
    for index, terms in enumerate(term_sets):
        shared = question & terms
        if len(shared) < minimum:
            continue
        weight = sum(1 + math.log((1 + len(passages)) / (1 + document_frequency[t])) for t in sorted(shared))
        scores.append((weight, index))
    scores.sort(key=lambda item: (-item[0], item[1]))
    result["passages"] = [passages[index] for _, index in scores[:min(limit, 3)]]
    return result
