"""Build six policy PDFs. Usage: python -m scripts.generate_policies [output_folder]"""
import sys
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table
from app import config
from scripts.policy_content import DOCS

NOTICE = ("Fictional document. FoodFlow Delivery Services and this policy were created solely for "
          "education and demonstration. It is not the policy of any real organisation.")
S = getSampleStyleSheet()
P = lambda t, style="BodyText": Paragraph(t, S[style])


def box(rows):
    table = Table([[P(a, "Heading5"), P(b)] for a, b in rows], colWidths=[105, 340])
    table.setStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF1FB")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP")])
    return table


def footer(canvas, doc):
    canvas.setFont("Helvetica", 7)
    canvas.drawString(50, 28, "Fictional educational policy - FoodFlow Delivery Services - v1.0")
    canvas.drawRightString(545, 28, f"Page {doc.page}")


def build(name, raw, folder):
    title = name[3:].replace("_", " ")
    code = f"FF-{name[:2]}"
    areas = [line.split("|") for line in raw.strip().splitlines()]
    story = [Spacer(1, 180), P(title, "Title"), P(f"Document {code} - Version 1.0", "Heading3"),
             P(NOTICE), PageBreak(), P("Table of Contents", "Heading1")]
    for i, a in enumerate(areas):
        story.append(P(f"{i+1}. {a[0]} (pages {4+i*4}-{7+i*4})"))
    story += [PageBreak(), P("Definitions and revision history", "Heading1"), box([
        ("Customer", "Account holder who placed an order."), ("Order ID", "Identifier ORD-FF-####."),
        ("Supervisor", "Human allowed to approve sensitive requests."),
        ("Simulated action", "A recorded decision with no real transaction."),
        ("Revision 1.0", "First educational release, December 2026.")]), PageBreak()]
    for i, (topic, rule, steps, evidence, exception, escalation, case, outcome) in enumerate(areas, 1):
        ref = f"{code}.{i}"
        steps = [s.strip() for s in steps.split(";")]
        story += [P(f"{ref} {topic}: the rule", "Heading1"), box([
            ("Clause", rule), ("Applies to", f"{title} cases about {topic.lower()}."),
            ("Evidence", evidence), ("Exception", exception)]), Spacer(1, 12), P(NOTICE, "Italic"), PageBreak(),
            P(f"{ref} {topic}: workflow", "Heading1")]
        story += [P(f"Step {n}. {s.capitalize()}.") for n, s in enumerate(steps, 1)]
        story += [Spacer(1, 12), box([("Check before acting", evidence), ("Decision basis", rule)]), PageBreak(),
                  P(f"{ref} {topic}: exceptions and escalation", "Heading1"), box([
                      ("Exception", exception), ("Escalate to", escalation),
                      ("Hand-over note", f"Record the order or ticket ID, {evidence.lower()}, and the reason."),
                      ("Customer message", f"Explain that the case is being handled under clause {ref}.")]),
                  PageBreak(), P(f"{ref} {topic}: practical scenario", "Heading1"), box([
                      ("Situation", case), ("Expected handling", outcome), ("Governing clause", rule),
                      ("If facts differ", f"{exception}. Otherwise escalate to: {escalation}.")]), PageBreak()]
    SimpleDocTemplate(str(folder / f"{name}.pdf"), pagesize=A4, title=title).build(
        story[:-1], onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else config.POLICY_DIR
    out.mkdir(parents=True, exist_ok=True)
    for name, raw in DOCS.items():
        build(name, raw, out)
    print(f"Wrote {len(DOCS)} PDFs to {out}")
