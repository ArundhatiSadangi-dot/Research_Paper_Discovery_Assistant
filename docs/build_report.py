"""Render the local report and executed transcripts as a readable, offline PDF."""
from __future__ import annotations

import re
import textwrap
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    CondPageBreak,
    KeepTogether,
    LongTable,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent


def inline(text: str) -> str:
    text = escape(text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r'<font name="Courier">\1</font>', text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)


def render_markdown(text: str, styles, width: float) -> list:
    """Render the report's headings, tables, paragraphs and fenced text locally."""
    story = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.extend(textwrap.wrap(lines[i], width=140, replace_whitespace=False,
                                           drop_whitespace=False) or [""])
                i += 1
            if i == len(lines):
                raise ValueError("Unclosed fenced code block in report input")
            block_flowables = [
                Preformatted("\n".join(block), styles["CodeBlock"]),
                Spacer(1, 3 * mm),
            ]
            if story and isinstance(story[-1], Paragraph):
                previous = story[-1]
                if previous.style.name.startswith("Heading"):
                    block_flowables.insert(0, story.pop())
                elif previous.getPlainText().startswith("Figure "):
                    block_flowables.insert(0, story.pop())
                    while (story and isinstance(story[-1], Paragraph)
                           and story[-1].style.name.startswith("Heading")):
                        block_flowables.insert(0, story.pop())
            story.append(KeepTogether(block_flowables))
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [cell.strip() for cell in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                    rows.append(cells)
                i += 1
            columns = len(rows[0])
            if any(len(row) != columns for row in rows):
                raise ValueError("Inconsistent report table column count")
            data = [[Paragraph(inline(cell), styles["TableCell"]) for cell in row]
                    for row in rows]
            table = LongTable(data, colWidths=[width / columns] * columns,
                              repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e4edf5")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aabba")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.extend([table, Spacer(1, 3 * mm)])
            continue
        heading = re.match(r"^(#{1,3}) (.+)$", line)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2)
            if level == 2 and re.match(r"(?:[2-9]|10)\. ", title) and story:
                story.append(CondPageBreak(50 * mm))
            story.append(Paragraph(inline(title), styles[f"Heading{level}"]))
            i += 1
            continue
        paragraph = [line]
        i += 1
        while (i < len(lines) and lines[i].strip()
               and not lines[i].startswith(("#", "|", "```", "- "))
               and not paragraph[0].startswith("- ")):
            paragraph.append(lines[i])
            i += 1
        story.append(Paragraph(inline(" ".join(paragraph)), styles["BodyText"]))
    return story


def main() -> None:
    styles = getSampleStyleSheet()
    styles["BodyText"].fontSize = 10
    styles["BodyText"].leading = 14
    styles["BodyText"].spaceAfter = 6
    styles.add(ParagraphStyle("TableCell", fontName="Helvetica", fontSize=8.5,
                              leading=11, alignment=TA_LEFT, splitLongWords=True))
    styles.add(ParagraphStyle("CodeBlock", fontName="Courier", fontSize=8,
                              leading=10, spaceAfter=6))
    output = ROOT / "docs" / "Group_99_A1_PhaseI_Report.pdf"
    doc = SimpleDocTemplate(
        str(output), pagesize=landscape(A4), leftMargin=16 * mm, rightMargin=16 * mm,
        topMargin=15 * mm, bottomMargin=16 * mm,
        title="Research Paper Discovery Assistant - Group 99 - Phase I",
        author="Group 99",
    )
    story = render_markdown((ROOT / "docs" / "REPORT.md").read_text(encoding="utf-8"),
                            styles, doc.width)
    story.extend([PageBreak(), Paragraph("Appendix A: Executed conversation transcripts",
                                        styles["Heading1"])])
    story.extend(render_markdown(
        (ROOT / "evidence" / "transcripts.md").read_text(encoding="utf-8"), styles, doc.width))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(16 * mm, 8 * mm, "Group 99 | Phase I | Pending evidence is labelled")
        canvas.drawRightString(landscape(A4)[0] - 16 * mm, 8 * mm, str(document.page))
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Created {output}")


if __name__ == "__main__":
    main()
