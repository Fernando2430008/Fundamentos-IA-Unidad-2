"""Reportes autónomos generados por la aplicación Python, sin servicios externos."""
from __future__ import annotations

import io
import math
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .algorithms import Run, Step, number
from .geometry import bounds, edge_points

INK, PLUM, GREEN, YELLOW = "344252", "78445F", "BBD8AE", "FFF1A6"


def _register_fonts():
    import reportlab
    directory = Path("C:/Windows/Fonts")
    regular, bold = directory / "segoeui.ttf", directory / "segoeuib.ttf"
    if not regular.exists() or not bold.exists():
        directory = Path(reportlab.__file__).parent / "fonts"
        regular, bold = directory / "Vera.ttf", directory / "VeraBd.ttf"
    pdfmetrics.registerFont(TTFont("Report", str(regular)))
    pdfmetrics.registerFont(TTFont("ReportBold", str(bold)))
    pdfmetrics.registerFontFamily("Report", normal="Report", bold="ReportBold", italic="Report", boldItalic="ReportBold")


_register_fonts()


def _node_color(node_id, run, step):
    color = "#ffffff"
    if step and node_id in step.visited:
        color = "#c4d8d1"
    if step and node_id in step.frontier:
        color = "#b9d7ea"
    if node_id == run.source or (step and step.kind == "result" and node_id in run.path):
        color = "#8acbb4"
    if node_id == run.target:
        color = "#b5b1e4"
    if step and node_id in step.updated:
        color = "#f3d68e"
    if step and node_id == step.current:
        color = "#edb872"
    return color


class GraphDrawing(Flowable):
    def __init__(self, run: Run, step: Step | None, width=770, height=248):
        super().__init__()
        self.run, self.step, self.width, self.height = run, step, width, height

    def draw(self):
        graph, step, run, c = self.run.graph, self.step, self.run, self.canv
        left, top, right, bottom = bounds(graph)
        scale = min(self.width / (right - left), self.height / (bottom - top))
        c.saveState()
        c.setFillColor(colors.white)
        c.rect(0, 0, self.width, self.height, fill=1, stroke=0)
        c.translate((self.width - (right - left) * scale) / 2, (self.height - (bottom - top) * scale) / 2)
        c.scale(scale, scale)
        def xy(p):
            return p[0] - left, bottom - p[1]
        for edge in graph.edges:
            start, controls, end, label, arrow = edge_points(graph, edge)
            color, line_width = "#78445f", 2
            if step and step.kind == "result" and edge.id in run.path_edges:
                color, line_width = "#23876c", 5
            elif step and edge.id == step.edge_id:
                color, line_width = "#dc9235", 5
            c.setStrokeColor(colors.HexColor(color))
            c.setLineWidth(line_width)
            path = c.beginPath()
            path.moveTo(*xy(start))
            path.curveTo(*xy(controls[0]), *xy(controls[1]), *xy(end))
            c.drawPath(path)
            c.setFillColor(colors.HexColor(color))
            path = c.beginPath()
            path.moveTo(*xy(arrow[0]))
            path.lineTo(*xy(arrow[1]))
            path.lineTo(*xy(arrow[2]))
            path.close()
            c.drawPath(path, fill=1, stroke=0)
            x, y = xy(label)
            text = number(edge.weight)
            width = c.stringWidth(text, "Report", 16) + 8
            c.setFillColor(colors.white)
            c.rect(x - width / 2, y - 10, width, 22, fill=1, stroke=0)
            c.setFillColor(colors.HexColor("#442c3b"))
            c.setFont("Report", 16)
            c.drawCentredString(x, y - 5, text)
        for node in graph.nodes:
            x, y = xy((node.x, node.y))
            c.setFillColor(colors.HexColor(_node_color(node.id, run, step)))
            c.setStrokeColor(colors.HexColor("#afb9c5"))
            c.setLineWidth(2)
            c.circle(x, y, 18, fill=1)
            c.setFillColor(colors.HexColor("#332430"))
            label_width = c.stringWidth(node.id, "ReportBold", 16)
            font_size = min(16, 28 * 16 / max(label_width, 1))
            c.setFont("ReportBold", font_size)
            c.drawCentredString(x, y - font_size * .28, node.id)
        c.restoreState()


def _graph_png(run):
    # Imagen para Excel. La geometría y los colores coinciden con el lienzo nativo.
    graph, step = run.graph, run.steps[-1]
    left, top, right, bottom = bounds(graph)
    scale = min(1200 / (right - left), 740 / (bottom - top))
    im = Image.new("RGB", (1200, 740), "#ffffff")
    draw = ImageDraw.Draw(im)
    # Usa la misma fuente incrustada del PDF también fuera de Windows.
    font_path = pdfmetrics.getFont("Report").face.filename
    font = ImageFont.truetype(str(font_path), 14)
    def xy(point):
        return ((point[0] - left) * scale + (1200 - (right - left) * scale) / 2,
                (point[1] - top) * scale + (740 - (bottom - top) * scale) / 2)
    for edge in graph.edges:
        a, cs, b, label, arrow = edge_points(graph, edge)
        points = []
        for t_index in range(41):
            t = t_index / 40
            points.append(xy(tuple((1 - t)**3 * a[k] + 3 * (1 - t)**2 * t * cs[0][k] +
                                  3 * (1 - t) * t*t * cs[1][k] + t**3 * b[k] for k in (0, 1))))
        color = "#23876c" if edge.id in run.path_edges else "#78445f"
        draw.line(points, fill=color, width=3 if edge.id in run.path_edges else 2)
        draw.polygon([xy(p) for p in arrow], fill=color)
        text, (x, y) = number(edge.weight), xy(label)
        box = draw.textbbox((x, y), text, font=font, anchor="mm")
        draw.rectangle((box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2), fill="#ffffff")
        draw.text((x, y), text, font=font, fill="#442c3b", anchor="mm")
    for node in graph.nodes:
        x, y = xy((node.x, node.y))
        r = 18 * scale
        color = _node_color(node.id, run, step)
        draw.ellipse((x-r, y-r, x+r, y+r), fill=color, outline="#afb9c5", width=2)
        label_font = ImageFont.truetype(str(font_path), max(1, round(16 * scale)))
        text_width = draw.textlength(node.id, font=label_font)
        if text_width > 28 * scale:
            label_font = ImageFont.truetype(str(font_path), max(1, int(label_font.size * 28 * scale / text_width)))
        draw.text((x, y), node.id, font=label_font, fill="#332430", anchor="mm")
    stream = io.BytesIO()
    im.save(stream, format="PNG")
    stream.seek(0)
    return stream


def _cell_value(value):
    if isinstance(value, float) and math.isinf(value):
        return number(value)
    return "—" if value is None else value


def _write(ws, row, col, value, fill=None, bold=False):
    cell = ws.cell(row, col, _cell_value(value))
    # Los nombres y explicaciones son texto aunque comiencen con '='.
    if isinstance(cell.value, str):
        cell.data_type = "s"
    cell.font = Font(name="Arial", size=10, color=INK, bold=bold)
    cell.alignment = Alignment(horizontal="right" if isinstance(cell.value, (int, float)) else "left",
                               vertical="center")
    if isinstance(cell.value, (int, float)):
        numeric = float(cell.value)
        if numeric.is_integer():
            cell.number_format = "0"
        elif abs(numeric) < .000001:
            cell.number_format = "0.##############E+00"
        else:
            cell.number_format = "0.###############"
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill)
    return cell


def _header(ws, row, labels, start=1):
    for col, label in enumerate(labels, start):
        cell = _write(ws, row, col, label, PLUM, True)
        cell.font = Font(name="Arial", size=10, color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[row].height = 24


def export_excel(run: Run, path: str | Path):
    if run.algorithm != "Floyd-Warshall" and len(run.steps) * 7 - 1 > 1_048_576:
        raise ValueError("El detalle de vectores supera el límite de filas de Excel. "
                         "Reduce el número de nodos o aristas para exportar este proceso.")
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultado"
    ws.sheet_properties.tabColor = PLUM
    _write(ws, 2, 1, f"{run.algorithm} · proceso de solución", bold=True).font = Font(name="Arial", size=16, color=INK, bold=True)
    status = {"ok": "Solución encontrada", "unreachable": "Sin recorrido", "negative_cycle": "Ciclo negativo"}[run.status]
    for row, label, value in [(4, "Inicio", run.source), (5, "Fin", run.target), (6, "Estado", status),
                              (7, "Costo", run.cost), (8, "Recorrido", " → ".join(run.path) or "Sin recorrido finito"),
                              (9, "Pasos", len(run.steps)), (10, "Pesos convertidos a positivos", run.converted)]:
        _write(ws, row, 1, label, bold=True)
        _write(ws, row, 2, value)
    ws.merge_cells("A12:H14")
    _write(ws, 12, 1, run.note + " El detalle conserva el orden de nodos y aristas de la ejecución.")
    ws["A12"].alignment = Alignment(wrap_text=True, vertical="center")
    image = ExcelImage(_graph_png(run))
    image.width, image.height = 960, 592
    ws.add_image(image, "A16")
    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 70
    data = wb.create_sheet("Grafo")
    _write(data, 2, 1, "Nodos y aristas utilizados", bold=True)
    _header(data, 4, ["Nodo", "X", "Y"])
    for row, node in enumerate(run.graph.nodes, 5):
        for col, value in enumerate((node.id, node.x, node.y), 1):
            _write(data, row, col, value)
    _header(data, 4, ["ID", "Origen", "Destino", "Peso original", "Peso utilizado"], 5)
    originals = {e.id: e.weight for e in (run.original_graph or run.graph).edges}
    for row, edge in enumerate(run.graph.edges, 5):
        for col, value in enumerate((edge.id, edge.source, edge.target, originals[edge.id], edge.weight), 5):
            _write(data, row, col, value)
    history = wb.create_sheet("Pasos")
    labels = ["Paso", "Iteración", "Operación", "Nodo", "Arista", "Comparación", "¿Mejora?", "Explicación", "Frontera"]
    _header(history, 1, labels)
    edges = {e.id: e for e in run.graph.edges}
    for row, step in enumerate(run.steps, 2):
        edge = edges.get(step.edge_id)
        values = [row - 2, step.iteration, step.title, step.current,
                  f"{edge.source} → {edge.target} ({number(edge.weight)})" if edge else None,
                  step.comparison, "Sí" if step.accepted else "No" if step.accepted is False else "—",
                  step.description, ", ".join(step.frontier)]
        for col, value in enumerate(values, 1):
            _write(history, row, col, value)
        history.cell(row, 8).alignment = Alignment(wrap_text=True, vertical="center")
        history.cell(row, 9).alignment = Alignment(wrap_text=True, vertical="center")
        history.row_dimensions[row].height = min(400, max(24, 15 * max(math.ceil(len(step.description) / 85), math.ceil(len(values[8]) / 43)) + 6))
    history.auto_filter.ref = history.dimensions
    for col in (3, 6, 8, 9):
        history.column_dimensions[get_column_letter(col)].width = {3: 42, 6: 58, 8: 90, 9: 45}[col]
    if run.algorithm == "Floyd-Warshall":
        matrices = wb.create_sheet("Matrices")
        row, ids, count = 2, run.graph.ids, len(run.graph.nodes)
        for step in run.steps:
            if step.kind == "result":
                continue
            _write(matrices, row, 1, step.title, bold=True)
            _write(matrices, row + 1, 1, "Matriz de distancias D", bold=True)
            _write(matrices, row + 1, count + 4, "Matriz de recorridos R (primer salto)", bold=True)
            _header(matrices, row + 2, ["De / a"] + ids)
            _header(matrices, row + 2, ["De / a"] + ids, count + 4)
            changes = {(a, b) for a, b, *_ in step.changes}
            for i, node in enumerate(ids):
                for offset, matrix in [(1, step.matrix), (count + 4, step.routes)]:
                    _write(matrices, row + 3 + i, offset, node, GREEN if node == step.current else "ECE7EC", True).alignment = Alignment(horizontal="center", vertical="center")
                    for j, dest in enumerate(ids):
                        fill = YELLOW if (node, dest) in changes else GREEN if step.current in (node, dest) else None
                        _write(matrices, row + 3 + i, offset + j + 1, matrix[i][j], fill).alignment = Alignment(horizontal="center", vertical="center")
            row += count + 6
        changes_sheet = wb.create_sheet("Cambios de matrices")
        _header(changes_sheet, 1, ["Iteración", "Intermedio", "Origen", "Destino", "Antes", "Después", "Primer salto"])
        row = 2
        for step in run.steps:
            if step.kind == "matrix":
                for a, b, old, new, hop in step.changes:
                    for col, value in enumerate((step.iteration, step.current, a, b, old, new, hop), 1):
                        _write(changes_sheet, row, col, value)
                    row += 1
        changes_sheet.auto_filter.ref = changes_sheet.dimensions
        matrices.freeze_panes = "B5"
    else:
        vectors = wb.create_sheet("Vectores")
        row, ids = 2, run.graph.ids
        for index, step in enumerate(run.steps):
            _write(vectors, row, 1, f"Paso {index}: {step.title}", bold=True)
            _header(vectors, row + 1, ["V"] + ids)
            for offset, label, values in [(2, "d / g", step.distances), (3, "π", step.predecessors)]:
                _write(vectors, row + offset, 1, label, bold=True)
                for col, node in enumerate(ids, 2):
                    _write(vectors, row + offset, col, values[node], YELLOW if node in step.updated else None).alignment = Alignment(horizontal="center", vertical="center")
            _write(vectors, row + 4, 1, "Estado", bold=True)
            for col, node in enumerate(ids, 2):
                state = "Cerrado" if node in step.visited else "Frontera" if node in step.frontier else "—"
                _write(vectors, row + 4, col, state).alignment = Alignment(horizontal="center", vertical="center")
            row += 7
        if run.heuristic:
            hws = wb.create_sheet("Heurística A estrella")
            _header(hws, 1, ["Nodo", "h(n)"])
            for row, node in enumerate(ids, 2):
                _write(hws, row, 1, node)
                _write(hws, row, 2, run.heuristic[node])
        vectors.freeze_panes = "B4"
    for sheet in wb:
        sheet.sheet_view.showGridLines = False
        if sheet.title not in ("Resultado", "Matrices", "Vectores"):
            sheet.freeze_panes = "B2" if sheet.title != "Grafo" else "B5"
        for col in range(1, sheet.max_column + 1):
            letter = get_column_letter(col)
            if letter not in sheet.column_dimensions:
                sheet.column_dimensions[letter].width = max(15, max(map(len, run.graph.ids)) + 2) if sheet.title in ("Matrices", "Vectores") else 15
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def _table(rows, widths=None, highlights=()):
    # Paragraph permite nombres largos sin invadir la siguiente columna.
    body_style = ParagraphStyle("TableBody", fontName="Report", fontSize=8, leading=10)
    header_style = ParagraphStyle("TableHeader", fontName="ReportBold", fontSize=8, leading=10, textColor=colors.white)
    rows = [[Paragraph(escape(str(value)).replace("\n", "<br/>"), header_style if i == 0 else body_style)
             for value in row] for i, row in enumerate(rows)]
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    style = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#78445f")),
             ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
             ("FONTNAME", (0, 0), (-1, 0), "ReportBold"),
             ("FONTNAME", (0, 1), (-1, -1), "Report"),
             ("FONTSIZE", (0, 0), (-1, -1), 8),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("LINEBELOW", (0, 0), (-1, 0), .6, colors.HexColor("#78445f"))]
    for col, row, color in highlights:
        style.append(("BACKGROUND", (col, row), (col, row), colors.HexColor(color)))
    table.setStyle(TableStyle(style))
    return table


def export_pdf(run: Run, path: str | Path):
    large = len(run.graph.nodes) > 16
    page = landscape(A3 if large else A4)
    width = page[0] - 64
    styles = getSampleStyleSheet()
    for style in styles.byName.values():
        style.fontName = "ReportBold" if style.name.startswith("Heading") else "Report"
    styles.add(ParagraphStyle(name="StepText", fontName="Report", fontSize=9, leading=12, spaceAfter=5))
    styles.add(ParagraphStyle(name="ReportTitle", fontName="ReportBold", fontSize=20, leading=24, textColor=colors.HexColor("#78445f"), spaceAfter=12))
    def p(text, style="StepText"):
        # La fuente TrueType incrustada conserva español y símbolos matemáticos.
        return Paragraph(escape(str(text)).replace("—", "-").replace("→", "&rarr;").replace("−", "-")
                         .replace("π", "&pi;"), styles[style])
    story = [p(f"{run.algorithm} · proceso de solución", "ReportTitle"),
             p(f"Inicio: {run.source}    Fin: {run.target}    Pasos: {len(run.steps)}"),
             p(run.summary), p(run.note), GraphDrawing(run, run.steps[-1], width, 480 if large else 330), Spacer(1, 12),
             p("Verde: recorrido final. Naranja: nodo o arista actual. Amarillo: costo actualizado. "
               "∞: nodo inalcanzable. Las aristas son dirigidas y se recorren en el orden registrado.")]
    if run.algorithm == "Floyd-Warshall":
        ids = run.graph.ids
        for step in run.steps:
            if step.kind == "result":
                continue
            story.extend([PageBreak(), p(step.title, "Heading2"), p(step.description), p(step.comparison)])
            first_block = True
            for title, matrix in [("Matriz de distancias D", step.matrix), ("Matriz de recorridos R (primer salto)", step.routes)]:
                name_width = max(pdfmetrics.stringWidth(node, "ReportBold", 8) for node in ids) + 12
                block_size = min(20 if large else 12, max(1, int(width / max(50, name_width)) - 1))
                for start in range(0, len(ids), block_size):
                    subset = ids[start:start+block_size]
                    if large and not first_block:
                        story.extend([PageBreak(), p(step.title, "Heading2")])
                    first_block = False
                    story.append(p(f"{title} · destinos {start + 1} a {start + len(subset)} de {len(ids)}", "Heading3"))
                    rows = [[f"{'D' if title.startswith('Matriz de distancias') else 'R'} k={step.iteration}\nDe / a"] + subset]
                    highlights = []
                    changed = {(a, b) for a, b, *_ in step.changes}
                    for i, node in enumerate(ids):
                        rows.append([node] + [number(matrix[i][j]) if title.startswith("Matriz de distancias") else
                                             (matrix[i][j] or "-") for j in range(start, start + len(subset))])
                        for col, dest in enumerate(subset, 1):
                            color = "#fff1a6" if (node, dest) in changed else "#bbd8ae" if step.current in (node, dest) else None
                            if color:
                                highlights.append((col, i+1, color))
                    story.extend([_table(rows, [width / len(rows[0])] * len(rows[0]), highlights), Spacer(1, 12)])
            if step.changes:
                story.append(p("Actualizaciones de esta iteración", "Heading3"))
                story.append(_table([["Origen", "Destino", "Antes", "Después", "Primer salto"]] +
                                    [[a, b, number(old), number(new), hop or "-"] for a, b, old, new, hop in step.changes],
                                    [width / 5] * 5))
    else:
        for index, step in enumerate(run.steps):
            story.extend([PageBreak(), p(f"Paso {index} · {step.title}", "Heading2"),
                          p(step.comparison + ("  Respuesta: SÍ." if step.accepted else "  Respuesta: NO." if step.accepted is False else "")),
                          p(step.description), GraphDrawing(run, step, width, 480 if large else 230), Spacer(1, 6)])
            ids = run.graph.ids
            for start in range(0, len(ids), 10):
                subset = ids[start:start+10]
                rows = [["V"] + subset, ["d / g"] + [number(step.distances[n]) for n in subset],
                        ["predecesor"] + [step.predecessors[n] or "-" for n in subset]]
                highlights = [(col, 1, "#fff1a6") for col, n in enumerate(subset, 1) if n in step.updated]
                story.extend([_table(rows, [62] + [(width - 62) / len(subset)] * len(subset), highlights), Spacer(1, 3)])
            if run.heuristic:
                story.append(p("Frontera: " + ", ".join(f"{n} (g={number(step.distances[n])}, h={number(run.heuristic[n])}, "
                                                       f"f={number(step.distances[n]+run.heuristic[n])})" for n in step.frontier)))
            elif step.frontier:
                story.append(p("Frontera por costo: " + ", ".join(f"{n} ({number(step.distances[n])})" for n in step.frontier)))
    def footer(canvas, doc):
        canvas.setFont("Report", 8)
        canvas.setFillColor(colors.HexColor("#657080"))
        canvas.drawString(32, 19, f"Graph Explorer | {run.algorithm}")
        canvas.drawRightString(page[0]-32, 19, str(doc.page))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=page, leftMargin=32, rightMargin=32,
                      topMargin=28, bottomMargin=32, title=f"{run.algorithm}: {run.source} a {run.target}",
                      author="Graph Explorer").build(story, onFirstPage=footer, onLaterPages=footer)
