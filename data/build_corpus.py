"""Render the synthetic corpus to PDFs and write the permitted-articles manifest."""
import json
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).parent))
from corpus_spec import PAPERS, RESTRICTED  # noqa: E402

OUT = Path(__file__).parent / "papers"


def render(paper: dict) -> Path:
    styles = getSampleStyleSheet()
    path = OUT / f"{paper['id']}.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, title=paper["title"], author=paper["authors"])
    story = [
        Paragraph(paper["title"], styles["Title"]),
        Paragraph(f"{paper['authors']} ({paper['year']})", styles["Normal"]),
        Spacer(1, 14),
    ]
    for heading, paras in paper["sections"]:
        story.append(Paragraph(heading, styles["Heading2"]))
        for p in paras:
            story += [Paragraph(p, styles["BodyText"]), Spacer(1, 6)]
    if paper["references"]:
        story.append(Paragraph("References", styles["Heading2"]))
        for i, ref in enumerate(paper["references"], 1):
            story.append(Paragraph(f"[{i}] {ref}.", styles["BodyText"]))
    doc.build(story)
    return path


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for paper in PAPERS:
        render(paper)
        manifest.append({
            "file": f"{paper['id']}.pdf", "id": paper["id"], "title": paper["title"],
            "authors": paper["authors"], "year": paper["year"],
            "license": "Synthetic - created for this project, free to index",
        })
    render(RESTRICTED)  # PDF exists on disk but is NOT in the manifest
    (OUT.parent / "permitted.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote {len(manifest)} permitted PDFs + 1 restricted PDF to {OUT}")


if __name__ == "__main__":
    main()
