"""Traduction des ventes en documents PDF avec ReportLab."""
from abc import ABC, abstractmethod
from io import BytesIO
from xml.sax.saxutils import escape
from .sales import ROOT, amount


class InvoiceExporter(ABC):
    @abstractmethod
    def export(self, sale):
        """Produire la facture et renvoyer son chemin."""


class ReportLabAdapter(InvoiceExporter):
    def __init__(self, directory=ROOT / "factures"):
        self.directory = directory

    def export(self, sale):
        try:
            from reportlab.platypus import SimpleDocTemplate
        except ImportError as exc:
            raise ValueError("Installez ReportLab avec python -m pip install -r requirements.txt") from exc
        buffer = BytesIO()
        document = SimpleDocTemplate(buffer, title=f"Facture {sale.number}",
                                     pagesize=(595, 842), leftMargin=36, rightMargin=36,
                                     topMargin=48, bottomMargin=60)
        document.build(self._elements(sale), onFirstPage=self._footer,
                       onLaterPages=self._footer)
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / f"facture_{sale.number:05d}.pdf"
        path.write_bytes(buffer.getvalue())
        return path

    @staticmethod
    def _footer(canvas, document):
        canvas.setFillColorRGB(.25, .37, .43)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(42, 32, "GROCERY MANAGER    /    Journal des ventes")
        canvas.drawRightString(552, 32, f"Page {document.page}")

    @staticmethod
    def _elements(sale):
        from reportlab.platypus import Paragraph, Spacer, Table
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.colors import HexColor
        ink, teal = "#173449", "#056C65"

        def label(text, size=10, color=ink, bold=False, right=False):
            style = ParagraphStyle("cell", fontName="Helvetica-Bold" if bold else "Helvetica",
                                   fontSize=size, leading=size+4, textColor=HexColor(color),
                                   alignment=2 if right else 0)
            return Paragraph(escape(str(text)), style)

        rows = [[label(t, 9, "#ffffff", True, i in (1, 2, 4))
                 for i, t in enumerate(["Produit", "Qté", "P.U. (DA)", "Promotion", "Total (DA)"])]]
        for line in sale.lines:
            rows.append([label(line.name), label(line.quantity, right=True),
                         label(amount(line.unit), right=True), label(line.promotion),
                         label(amount(line.total), bold=True, right=True)])
        table = Table(rows, colWidths=[139, 43, 88, 135, 106], repeatRows=1,
                      splitInRow=1, hAlign="LEFT", style=[
                          ("BACKGROUND", (0, 0), (-1, 0), HexColor(ink)),
                          ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#ebf5f4"), HexColor("#f6f8fa")]),
                          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                          ("TOPPADDING", (0, 0), (-1, -1), 9),
                          ("BOTTOMPADDING", (0, 0), (-1, -1), 9)])
        return [label("SUPÉRETTE    /    GROCERY MANAGER", 11, teal, True), Spacer(1, 22),
                label(f"Facture n° {sale.number:05d}", 25, ink, True), Spacer(1, 8),
                label(f"Date de vente : {sale.date}"), Spacer(1, 24), table, Spacer(1, 18),
                label(f"Total à payer   {amount(sale.total)} DA", 16, teal, True, True)]
