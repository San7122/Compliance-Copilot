"""The fictional sample corpus shipped in the repo must always ingest cleanly.

It is the default corpus for a fresh clone (docker-compose mounts
docs_sample_fabricated/ unless DOCS_HOST_DIR points elsewhere), so if these
documents stop parsing, the out-of-the-box quickstart breaks. Unlike the
Northwind policy corpus, these files are in the repository, so these tests
run everywhere -- including CI -- and must never skip.
"""

from pathlib import Path

from app.ingestion.pipeline import chunk_document

SAMPLE_DIR = Path(__file__).resolve().parents[3] / "docs_sample_fabricated"


def test_sample_corpus_is_present():
    assert SAMPLE_DIR.is_dir()
    assert len(sorted(SAMPLE_DIR.glob("*.md"))) == 5


def test_every_sample_document_chunks_with_a_title_and_body():
    for path in sorted(SAMPLE_DIR.glob("*.md")):
        parsed = chunk_document(path)
        assert parsed.title, f"{path.name}: no title"
        assert parsed.sections, f"{path.name}: no chunks"
        for section in parsed.sections:
            assert section.heading_path.startswith(parsed.title)
            assert section.body.strip(), f"{path.name}: empty chunk"


def test_sample_documents_are_labelled_fictional():
    for path in sorted(SAMPLE_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8").lower()
        assert "fictional" in text, f"{path.name}: not labelled fictional"
