"""Multi-font legacy Devanagari → Unicode engine.

Shared reordering core (font-agnostic) + one char-map per font family,
routed by font name. Add a font = add a LegacyFont(map, aliases).
"""
import os
import re

# ── shared reordering (works for any Preeti-style legacy font) ──────────
_C = "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह"
_M = "ािीुूृेैोौंँः"
_V = "ािीुूृेैोौ"
_H = "\u094d"
_REPH, _RAKAR = "\uf000", "\uf001"

def _reorder(s: str) -> str:
    s = s.replace(_RAKAR, _H + "र")                                       # ्र attaches
    s = re.sub(f"ि((?:[{_C}]{_H})*[{_C}])", r"\1ि", s)                    # i-matra
    s = re.sub(f"((?:[{_C}]{_H})*[{_C}][{_M}]*){_REPH}", _REPH + r"\1", s)# reph
    s = s.replace(_REPH, "र" + _H)
    s = re.sub(f"([ंँ])([{_V}])", r"\2\1", s)                             # anusvara order
    return s


class LegacyFont:
    """One font family: a char-map, its font-name aliases, optional pre-step."""
    def __init__(self, name, mapping, aliases, pre=None):
        self.name, self.mapping, self.aliases, self.pre = name, mapping, aliases, pre
        self._keys = sorted(mapping, key=len, reverse=True)   # longest-match

    def _sub(self, s):
        out, i, n = [], 0, len(s)
        while i < n:
            for k in self._keys:
                if s.startswith(k, i):
                    out.append(self.mapping[k]); i += len(k); break
            else:
                out.append(s[i]); i += 1
        return "".join(out)

    def convert(self, text):
        if self.pre:
            text = self.pre(text)
        return _reorder(self._sub(text))


# ── Preeti (and Preeti-layout compatible fonts) ────────────────────────
def _preeti_pre(text):
    # फ is drawn k…m; pull the m back to its k across any matra/reph bytes
    return re.sub(r"k([fFlL'\"\]\}\[\{+«|]*)m", r"km\1", text)

PREETI_MAP = {
    "cf]": "ओ", "cf}": "औ", "cf": "आ", "c": "अ", "O{": "ई", "O": "इ",
    "pm": "ऊ", "p": "उ", "C": "ऋ", "P": "ए",
    "km": "फ", "Km": "फ्", "If": "क्ष", "if": "ष", "i": "ष्", "I": "क्ष्",
    "s": "क", "S": "क्", "v": "ख", "V": "ख्", "u": "ग", "U": "ग्",
    "3": "घ", "ª": "ङ", "r": "च", "R": "च्", "5": "छ", "h": "ज", "H": "ज्",
    "´": "झ", "em": "झ", "~": "ञ्", "6": "ट", "7": "ठ", "8": "ड", "9": "ढ",
    "0f": "ण", "0": "ण", "t": "त", "T": "त्", "y": "थ", "Y": "थ्", "b": "द",
    "w": "ध", "W": "ध्", "g": "न", "G": "न्", "k": "प", "K": "प्", "a": "ब",
    "A": "ब्", "e": "भ", "E": "भ्", "d": "म", "D": "म्", "o": "य", "/": "र",
    "n": "ल", "N": "ल्", "j": "व", "J": "व्", "z": "श", "Z": "श्", ";": "स",
    ":": "स्", "x": "ह", "X": "ह्", "1": "ज्ञ", "j'm": "कु",
    "qm": "क्र", "q": "त्र", "Qm": "क्त", "Q": "त्त",
    "4": "द्ध", "2": "द्द", "B": "द्य", ">": "श्र", "¶": "ठ्ठ", "Ý": "ठ्ठ",
    "§": "ट्ट", "Î": "त्व", "å": "द्व", "·": "ङ्ग", "°": "ङ्क", "¡": "ज्ञ",
    "Ë": "ङ", "ˆ": "फ्", "¢": "द्ध", "¨": "ङ्ग", "¤": "झ्",
    "f]": "ो", "f}": "ौ", "f": "ा", "l": "ि", "L": "ी", "'": "ु", '"': "ू",
    "[": "ृ", "]": "े", "}": "ै", "+": "ं", "F": "ँ", "M": "ः", "¥": "र्",
    "?": "रु", "¿": "रू",
    "\\": _H, "|": _RAKAR, "«": _RAKAR, "{": _REPH,
    # ukar/uukar/chandrabindu/halant are drawn with a trailing 'm' hook in some
    # fonts (Himal/Preeti variants) — the 'm' is a composition artifact, drop it.
    "'m": "ु", '"m': "ू", "Fm": "ँ", "\\m": _H,
    ")": "०", "!": "१", "@": "२", "#": "३", "$": "४", "%": "५", "^": "६",
    "&": "७", "*": "८", "(": "९",
    "=": ".", "÷": "/", "-": "(", "_": ")",
    "æ": "\u201c", "Æ": "\u201d", "Ú": "\"",
}

PREETI = LegacyFont(
    "preeti", PREETI_MAP, pre=_preeti_pre,
    aliases={"preeti", "preetibold", "sworupshreenathbold", "shreenathextrabold",
             "aakriti", "aakritibold", "cvaakriti", "cvganesh"},
)

# ── Himali family (STUB — fill HIMALI_MAP after the probe, then register) ──
HIMALI_MAP = {}   # TODO: build from probe output, same workflow as Preeti
HIMALI = LegacyFont(
    "himali", HIMALI_MAP,
    aliases={"fontasyhimali", "fontasyhimalittnormal", "himalayattfont"},
)

# ── font routing (stem-based, so Bold/variant suffixes match automatically) ──
# Each family: (converter, [name-stems]). Order matters — distinct layouts first.
# A stem matches if it appears anywhere in the normalized font name, so
# "PreetiBold", "Kantipur2", "Fontasy Roman Himali" all route correctly.
# NOTE: "magar"/"magarakkharik" fonts render the Magar Akkha script (NOT
# Devanagari) — they must never route to a Preeti map, so they're absent here
# and fall through to passthrough.
_FAMILIES = [
    # Fontasy Himali / himalaya*: untested layout — checked FIRST so the broad
    # "himal" Preeti stem below can't grab them. Stays unmapped (safe passthrough).
    (HIMALI, ["fontasyhimali", "himalaya"]),
    # Preeti-layout family. Verified on real docs: preeti, kantipur, sworup,
    # shreenath, aakriti, hisab, ganesh/ganess, himalbold. Traditional Preeti-era
    # clones (sagarmatha, ritu, rukmini, aama, pasupati, himchuli) added by name.
    # NOTE: "hisab" is a DIGIT font (plain ASCII numerals), not Preeti-layout
    # for numbers — converting it turns page numbers into consonants, so it is
    # intentionally excluded and its digits pass through unchanged.
    (PREETI, ["preeti", "kantipur", "sagarmatha", "ritu", "rukmini", "aama",
              "sworup", "shreenath", "aakriti", "ganes",
              "himal", "himchuli", "pasupati", "pashupati"]),
]


def normalize_font(font: str) -> str:
    """'KENCDB+SworupShreenathBold' → 'sworupshreenathbold'."""
    return re.sub(r"[^a-z0-9]", "", font.split("+")[-1].lower())

def _match(font: str):
    """Return the LegacyFont whose stem matches this font name, or None."""
    nf = normalize_font(font)
    for conv, stems in _FAMILIES:
        if any(st in nf for st in stems):
            return conv
    return None

def detect_family(font: str):
    """Family name for a font, or None. 'himali:UNMAPPED' = known but no table yet."""
    conv = _match(font)
    if conv is None:
        return None
    return conv.name if conv.mapping else f"{conv.name}:UNMAPPED"

def is_legacy(font: str) -> bool:
    """True only for fonts we can actually convert (matched AND mapped)."""
    conv = _match(font)
    return conv is not None and bool(conv.mapping)

def convert_span(text: str, font: str) -> str:
    """Convert one span with the converter matching its font; else pass through.

    Unknown fonts and known-but-not-yet-mapped families (empty map) pass
    through unchanged — we never guess a mapping.
    """
    conv = _match(font)
    if conv is None or not conv.mapping:
        return text
    return conv.convert(text)


# ── PDF integration ────────────────────────────────────────────────────────
# These wrap the span-level converter so a loader can fix legacy-font text in a
# PDF's already-extracted markdown. Detection is by the PDF's embedded
# /BaseFont, so only known legacy families are touched — English, numbers, and
# unknown fonts are never altered.

def pdf_has_legacy_fonts(pdf_path) -> bool:
    """True if the PDF declares any font we can actually convert."""
    import fitz

    doc = fitz.open(pdf_path)
    try:
        for pno in range(doc.page_count):
            for f in doc.get_page_fonts(pno):
                if is_legacy(f[3]):          # f[3] = basefont name
                    return True
        return False
    finally:
        doc.close()


def build_legacy_replacements(pdf_path, min_len: int = 3) -> dict[str, str]:
    """{raw_span_text: converted} for legacy spans that actually change.

    Spans shorter than ``min_len`` (after strip) are skipped so a lone ASCII
    fragment (e.g. a single digit) can't corrupt non-legacy text via replace.
    """
    import fitz

    pairs: dict[str, str] = {}
    doc = fitz.open(pdf_path)
    try:
        for pno in range(doc.page_count):
            for block in doc[pno].get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        t = span["text"]
                        if len(t.strip()) < min_len or not is_legacy(span["font"]):
                            continue
                        conv = convert_span(t, span["font"])
                        if conv != t:
                            pairs[t] = conv
    finally:
        doc.close()
    return pairs


def convert_markdown_legacy(pdf_path, markdown: str, min_len: int = 3):
    """Replace legacy-font byte-runs in ``markdown`` with their Unicode form.

    Returns ``(new_markdown, stats)``. Longest spans are replaced first so a
    phrase is converted before any of its sub-fragments. Spans whose font isn't
    a known legacy family never enter the replacement set, so English / numbers
    pass through untouched.
    """
    pairs = build_legacy_replacements(pdf_path, min_len=min_len)
    replaced = 0
    for raw in sorted(pairs, key=len, reverse=True):
        if raw in markdown:
            markdown = markdown.replace(raw, pairs[raw])
            replaced += 1
    return markdown, {"legacy_spans": len(pairs), "replaced": replaced}


_NUMERIC_CELL = re.compile(r"^[\s\d.,()%+\-–—/०-९]+$")


def _spans_from_blocks(blocks):
    """Every span in already-extracted blocks, converted once.

    Returns ``[(rect, text), ...]``. Assigning these to cells geometrically
    avoids calling ``get_text()`` per cell — that turned a 42x7 table into
    ~300 full page parses and dominated ingestion time. Taking pre-extracted
    blocks also lets the caller parse each page only once.
    """
    import fitz

    out = []
    for block in blocks:
        for line in block.get("lines", []):
            for s in line["spans"]:
                text = convert_span(s["text"], s["font"])
                if text.strip():
                    out.append((fitz.Rect(s["bbox"]), text))
    return out


def _cell_grid(spans, tab) -> list[list[str]]:
    """Converted text for every cell of a table, reusing the page's spans.

    A span belongs to the cell containing its centre point.
    """
    import fitz

    grid: list[list[str]] = []
    for row in tab.rows:
        cells: list[str] = []
        for cb in row.cells:
            if cb is None:
                cells.append("")
                continue
            r = fitz.Rect(cb)
            parts = sorted(
                (sr.y0, sr.x0, txt)
                for sr, txt in spans
                if r.x0 <= (sr.x0 + sr.x1) / 2 <= r.x1
                and r.y0 <= (sr.y0 + sr.y1) / 2 <= r.y1
            )
            cells.append(" ".join("".join(p[2] for p in parts).split()))
        grid.append(cells)
    return grid


def _numeric_density(grid) -> float:
    """Fraction of non-empty cells that are purely numeric.

    Distinguishes a real borderless data table from multi-column prose: the
    text-alignment strategy happily reports a two-column narrative as a table,
    which shreds readable text. Financial tables are number-dense; prose is not.
    """
    values = [c for row in grid for c in row if c]
    if len(values) < 6:
        return 0.0
    return sum(1 for v in values if _NUMERIC_CELL.match(v)) / len(values)


def _grid_to_markdown(grid) -> str:
    """Render a cell grid as a markdown table.

    Real markdown (header + ``---`` separator) matters twice over: the LLM can
    no longer invent row/column associations, and the chunker's TABLE_RE
    recognises it and chunks it with header repetition.
    """
    # Drop noise rows — the text strategy strands lone matras (e.g. "ि") on
    # their own row; they carry no meaning once converted.
    rows = [r for r in grid if len("".join(r).strip()) >= 3]
    if len(rows) < 2:                     # header-only / banner: not a real table
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]

    # Drop near-empty columns — the text strategy invents narrow spurious
    # columns where a Devanagari matra lands at an odd x-position, which is
    # what produced the garbled headers on borderless tables.
    keep = [i for i in range(width) if sum(1 for r in rows if len(r[i].strip()) >= 2) >= 2]
    if len(keep) < 2:
        return ""
    rows = [[r[i] for i in keep] for r in rows]

    out = [
        "| " + " | ".join(rows[0]) + " |",
        "| " + " | ".join(["---"] * len(keep)) + " |",
    ]
    out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(out)


def convert_pdf_to_markdown(pdf_path) -> str:
    """Extract a PDF with PyMuPDF, converting legacy-font spans inline.

    Single-engine: because detection and text come from the *same* extractor,
    conversion is guaranteed (unlike replacing into another engine's output).
    Each span is converted by its own font; non-legacy spans pass through, so
    English / numbers stay intact.

    Tables are detected and emitted as markdown tables so row/column meaning
    survives — without this a table flattens into orphaned numbers and the LLM
    invents the mapping. Text and tables are interleaved in reading order.
    Emits ``[PAGE_N]`` after each page (the chunker treats it as the END of
    page N).
    """
    import fitz

    doc = fitz.open(pdf_path)
    pages: list[str] = []
    try:
        tables_on = os.environ.get("LEGACY_TABLE_EXTRACTION", "1") not in ("0", "false", "False")

        for pno in range(doc.page_count):
            page = doc[pno]
            blocks = page.get_text("dict", sort=True)["blocks"]   # parse page once

            # "lines" finds ruled tables cleanly. Many financial tables are
            # borderless, so fall back to "text" (alignment-based) only when
            # lines finds nothing, gated on numeric density so ordinary
            # two-column prose is never mistaken for a table.
            grids: list[tuple[float, list[list[str]]]] = []
            rects: list = []
            try:
                candidates = (
                    [t for t in page.find_tables().tables if t.row_count >= 2]
                    if tables_on else []
                )
                by_text = tables_on and not candidates
                if by_text:
                    # The text strategy is the expensive one and most pages are
                    # prose, so skip it unless the page carries enough digits to
                    # plausibly hold a data table. (Figures in these documents
                    # are typed as ASCII digits even in Nepali text.)
                    if sum(c.isdigit() for c in page.get_text()) < 40:
                        candidates = []
                    else:
                        candidates = [
                            t for t in page.find_tables(strategy="text").tables
                            if t.row_count >= 3 and t.col_count >= 3
                        ]
                if candidates:
                    spans = _spans_from_blocks(blocks)   # reuse the single parse
                    for t in candidates:
                        grid = _cell_grid(spans, t)
                        if by_text and _numeric_density(grid) < 0.4:
                            continue              # prose, not a data table
                        grids.append((t.bbox[1], grid))
                        rects.append(fitz.Rect(t.bbox))
            except Exception:
                grids, rects = [], []             # table detection is best-effort

            # (vertical position, text) so tables land in reading order
            items: list[tuple[float, str]] = []
            for top, grid in grids:
                md = _grid_to_markdown(grid)
                if md:
                    items.append((top, md))

            for block in blocks:
                bbox = fitz.Rect(block["bbox"])
                area = bbox.get_area()
                # skip blocks already emitted as part of a table
                if area and any((bbox & r).get_area() > 0.5 * area for r in rects):
                    continue
                for line in block.get("lines", []):
                    txt = "".join(convert_span(s["text"], s["font"]) for s in line["spans"])
                    if txt.strip():
                        items.append((line["bbox"][1], txt))

            items.sort(key=lambda it: it[0])
            page_text = "\n".join(t for _, t in items).strip()
            pages.append(f"{page_text}\n[PAGE_{pno + 1}]")
        return "\n".join(pages)
    finally:
        doc.close()
