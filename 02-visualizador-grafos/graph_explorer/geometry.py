"""Geometría compartida por el lienzo Qt y los reportes vectoriales."""
import math

from .model import Edge, Graph

RADIUS = 18


def bounds(graph: Graph):
    if not graph.nodes:
        return (0, 0, 1600, 977)
    xs = [n.x for n in graph.nodes]
    ys = [n.y for n in graph.nodes]
    # Las aristas curvas y los bucles pueden salir del rectángulo de los
    # centros. Incluye su geometría visible para ajustar también los reportes.
    for edge in graph.edges:
        start, controls, end, label, arrow = edge_points(graph, edge)
        xs.extend(_cubic_axis_bounds(start[0], controls[0][0], controls[1][0], end[0]))
        ys.extend(_cubic_axis_bounds(start[1], controls[0][1], controls[1][1], end[1]))
        xs.extend(point[0] for point in arrow)
        ys.extend(point[1] for point in arrow)
        # Una estimación conservadora evita depender de Qt o de las fuentes de
        # ReportLab; ambas superficies usan etiquetas de hasta 16 puntos.
        text = "0" if edge.weight == 0 else f"{edge.weight:.15g}"
        half_width = max(12, (len(text) * 11 + 8) / 2)
        xs.extend((label[0] - half_width, label[0] + half_width))
        ys.extend((label[1] - 12, label[1] + 12))
    return min(xs) - 60, min(ys) - 65, max(xs) + 60, max(ys) + 60


def _cubic_axis_bounds(p0, p1, p2, p3):
    """Extremos reales de una coordenada de una curva Bézier cúbica."""
    a = -p0 + 3 * p1 - 3 * p2 + p3
    b = 2 * (p0 - 2 * p1 + p2)
    c = p1 - p0
    candidates = [p0, p3]
    epsilon = 1e-12 * max(abs(a), abs(b), abs(c), 1)
    if abs(a) < epsilon:
        roots = [-c / b] if abs(b) >= epsilon else []
    else:
        discriminant = b * b - 4 * a * c
        roots = [(-b - math.sqrt(discriminant)) / (2 * a),
                 (-b + math.sqrt(discriminant)) / (2 * a)] if discriminant >= 0 else []
    for t in roots:
        if 0 < t < 1:
            candidates.append((1 - t)**3 * p0 + 3 * (1 - t)**2 * t * p1 +
                              3 * (1 - t) * t * t * p2 + t**3 * p3)
    return min(candidates), max(candidates)


def edge_points(graph: Graph, edge: Edge):
    nodes = {n.id: n for n in graph.nodes}
    a, b = nodes[edge.source], nodes[edge.target]
    dx, dy = b.x - a.x, b.y - a.y
    length = math.hypot(dx, dy)
    if edge.source == edge.target or length < 1:
        start = (a.x - 12, a.y - 15)
        end = (a.x + 12, a.y - 15)
        controls = ((a.x - 70, a.y - 100), (a.x + 70, a.y - 100))
    else:
        ux, uy = dx / length, dy / length
        curve = edge.curve
        # Aristas nuevas paralelas/recíprocas reciben curvatura automática.
        siblings = [e for e in graph.edges if (e.source, e.target) == (edge.source, edge.target)]
        reverse = any(e.source == edge.target and e.target == edge.source for e in graph.edges)
        if not curve and (len(siblings) > 1 or reverse):
            curve = 35 + 30 * siblings.index(edge)
        c1 = (a.x + dx / 3 - uy * curve, a.y + dy / 3 + ux * curve)
        c2 = (a.x + 2 * dx / 3 - uy * curve, a.y + 2 * dy / 3 + ux * curve)
        la = math.hypot(c1[0] - a.x, c1[1] - a.y) or 1
        lb = math.hypot(b.x - c2[0], b.y - c2[1]) or 1
        start = (a.x + RADIUS * (c1[0] - a.x) / la, a.y + RADIUS * (c1[1] - a.y) / la)
        end = (b.x - (RADIUS + 3) * (b.x - c2[0]) / lb, b.y - (RADIUS + 3) * (b.y - c2[1]) / lb)
        controls = (c1, c2)
    c1, c2 = controls
    t = edge.label_t
    label = tuple((1-t)**3 * start[k] + 3 * (1-t)**2 * t * c1[k] +
                  3 * (1-t) * t*t * c2[k] + t**3 * end[k] for k in (0, 1))
    angle = math.atan2(end[1] - c2[1], end[0] - c2[0])
    arrow = (end, (end[0] - 15 * math.cos(angle - 0.43), end[1] - 15 * math.sin(angle - 0.43)),
             (end[0] - 15 * math.cos(angle + 0.43), end[1] - 15 * math.sin(angle + 0.43)))
    return start, controls, end, label, arrow
