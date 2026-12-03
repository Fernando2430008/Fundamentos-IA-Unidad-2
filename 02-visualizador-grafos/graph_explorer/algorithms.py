"""Algoritmos instrumentados. Cada paso conserva su estado para poder retroceder."""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field

from .model import Edge, Graph

ALGORITHMS = ("Bellman-Ford", "Dijkstra", "Floyd-Warshall", "A*")
WEIGHT_MODES = ("auto", "original", "absolute")


def number(value: float | None) -> str:
    if value is None:
        return "—"
    if value == math.inf:
        return "∞"
    if value == -math.inf:
        return "−∞"
    # Con seis cifras 1 000 000 y 1 000 001 parecían iguales en comparaciones.
    return "0" if value == 0 else f"{value:.15g}"


@dataclass
class Step:
    title: str
    description: str
    iteration: int
    kind: str
    distances: dict[str, float]
    predecessors: dict[str, str | None]
    current: str | None = None
    edge_id: str | None = None
    updated: tuple[str, ...] = ()
    visited: tuple[str, ...] = ()
    frontier: tuple[str, ...] = ()
    comparison: str = ""
    accepted: bool | None = None
    matrix: tuple[tuple[float, ...], ...] | None = None
    routes: tuple[tuple[str | None, ...], ...] | None = None
    # (origen, destino, distancia anterior, candidata, nuevo primer salto)
    changes: tuple[tuple[str, str, float, float, str | None], ...] = ()


@dataclass
class Run:
    algorithm: str
    graph: Graph
    source: str
    target: str
    steps: list[Step]
    distances: dict[str, float]
    predecessors: dict[str, str | None]
    path: list[str] = field(default_factory=list)
    path_edges: list[str] = field(default_factory=list)
    status: str = "ok"
    note: str = ""
    heuristic: dict[str, float] = field(default_factory=dict)
    converted: int = 0
    original_graph: Graph | None = None
    weight_mode: str = "original"

    @property
    def cost(self):
        return self.distances[self.target]

    @property
    def summary(self):
        if self.status == "negative_cycle":
            return "Un ciclo negativo afecta al destino. No existe un costo mínimo finito."
        if self.status == "unreachable":
            return f"No existe un recorrido dirigido de {self.source} a {self.target}."
        return f"Recorrido: {' → '.join(self.path)}. Costo total: {number(self.cost)}."


def weight_mode_for(algorithm: str, mode: str = "auto") -> str:
    """Resolver la presentación de pesos sin modificar el grafo guardado."""
    if algorithm not in ALGORITHMS:
        raise ValueError("Algoritmo no reconocido.")
    if mode not in WEIGHT_MODES:
        raise ValueError("Modo de pesos no reconocido. Elige automático, originales o valores absolutos.")
    return ("original" if algorithm == "Bellman-Ford" else "absolute") if mode == "auto" else mode


def _trace(graph, algorithm, source, target, weight_mode):
    graph.validate()
    effective_mode = weight_mode_for(algorithm, weight_mode)
    if source not in graph.ids or target not in graph.ids:
        raise ValueError("Selecciona nodos de inicio y fin existentes.")
    negative_count = sum(e.weight < 0 for e in graph.edges)
    if effective_mode == "original" and negative_count and algorithm in ("Dijkstra", "A*"):
        raise ValueError(f"{algorithm} no admite pesos negativos. Elige «Valores absolutos» o usa Bellman-Ford o Floyd-Warshall.")
    positive = effective_mode == "absolute"
    effective = graph.copy(positive=positive)
    converted = negative_count if positive else 0
    return effective, converted, effective_mode


def _path(source, target, predecessors, edge_predecessors):
    nodes, edges, seen = [target], [], set()
    while nodes[-1] != source:
        node = nodes[-1]
        if node in seen or predecessors.get(node) is None:
            return [], []
        seen.add(node)
        edges.append(edge_predecessors[node])
        nodes.append(predecessors[node])
    return nodes[::-1], edges[::-1]


def execute(graph: Graph, algorithm: str, source: str, target: str, *, weight_mode: str = "auto") -> Run:
    effective, converted, effective_mode = _trace(graph, algorithm, source, target, weight_mode)
    if algorithm == "Floyd-Warshall":
        run = _floyd(effective, source, target)
    elif algorithm == "Bellman-Ford":
        run = _bellman(effective, source, target)
    else:
        run = _search(effective, source, target, algorithm)
    run.converted = converted
    run.original_graph = graph.copy()
    run.weight_mode = effective_mode
    if converted:
        run.note = f"Se usó el valor absoluto de {converted} pesos negativos. " + run.note
    elif effective_mode == "original":
        run.note = "Se conservaron los pesos originales del grafo. " + run.note
    else:
        run.note = "Se usaron los valores absolutos de los pesos del grafo. " + run.note
    return run


def _bellman(graph: Graph, source: str, target: str) -> Run:
    d = dict.fromkeys(graph.ids, math.inf)
    p = dict.fromkeys(graph.ids, None)
    pe = {}
    d[source] = 0.0
    steps = []

    def add(title, description, iteration, kind, **kwargs):
        steps.append(Step(title, description, iteration, kind, d.copy(), p.copy(), **kwargs))

    add("Inicialización", "d[inicio] = 0; los demás costos son ∞. Los predecesores están vacíos.", 0, "init", current=source)
    for iteration in range(1, len(graph.nodes)):
        changed = False
        for index, edge in enumerate(graph.edges, 1):
            u, v, w = edge.source, edge.target, edge.weight
            old, candidate, du = d[v], d[u] + w, d[u]
            accepted = candidate < old
            if accepted:
                d[v], p[v], pe[v] = candidate, u, edge.id
                changed = True
            comparison = f"¿{number(old)} > {number(du)} + ({number(w)}) = {number(candidate)}?"
            description = (f"Actualizar d[{v}] a {number(candidate)} y π[{v}] a {u}." if accepted else
                           (f"{u} aún es inalcanzable; no se modifica {v}." if du == math.inf else "El candidato no mejora el costo actual."))
            add(f"Pasada {iteration} · arista {index}/{len(graph.edges)}", description, iteration, "relax",
                current=u, edge_id=edge.id, updated=(v,) if accepted else (), comparison=comparison, accepted=accepted)
        add(f"Fin de la pasada {iteration}", "Hubo mejoras; se continúa." if changed else
            "No hubo mejoras. Las distancias se estabilizaron y se detienen las pasadas.", iteration, "pass")
        if not changed:
            break

    affected = set()
    for index, edge in enumerate(graph.edges, 1):
        candidate = d[edge.source] + edge.weight
        accepted = candidate < d[edge.target]
        if accepted:
            affected.add(edge.target)
        add(f"Verificación · arista {index}/{len(graph.edges)}",
            "Esta arista todavía mejora: evidencia de ciclo negativo alcanzable." if accepted else
            "La arista satisface d[v] ≤ d[u] + w(u,v).", len(graph.nodes), "check",
            current=edge.source, edge_id=edge.id, accepted=accepted,
            comparison=f"¿{number(d[edge.target])} > {number(d[edge.source])} + ({number(edge.weight)}) = {number(candidate)}?")
    if affected:
        adjacency = {n: [] for n in graph.ids}
        for edge in graph.edges:
            adjacency[edge.source].append(edge.target)
        queue = list(affected)
        for node in queue:
            for neighbor in adjacency[node]:
                if neighbor not in affected:
                    affected.add(neighbor)
                    queue.append(neighbor)
        for node in affected:
            d[node], p[node] = -math.inf, None
    run = Run("Bellman-Ford", graph, source, target, steps, d.copy(), p.copy())
    if target in affected:
        run.status = "negative_cycle"
    elif d[target] == math.inf:
        run.status = "unreachable"
    else:
        run.path, run.path_edges = _path(source, target, p, pe)
    if affected:
        run.note = "Ciclo negativo alcanzable: los nodos afectados se marcan con −∞."
    add("Resultado", run.summary, len(graph.nodes), "result", updated=tuple(n for n in graph.ids if n in affected))
    return run


def _search(graph: Graph, source: str, target: str, algorithm: str) -> Run:
    d = dict.fromkeys(graph.ids, math.inf)
    p = dict.fromkeys(graph.ids, None)
    pe = {}
    d[source] = 0.0
    adjacency = {n: [] for n in graph.ids}
    positions = {n.id: (n.x, n.y) for n in graph.nodes}
    for edge in graph.edges:
        adjacency[edge.source].append(edge)
    scale = 0.0
    if algorithm == "A*":
        ratios = [e.weight / math.dist(positions[e.source], positions[e.target]) for e in graph.edges
                  if math.dist(positions[e.source], positions[e.target]) > 0]
        scale = min(ratios, default=0.0)
    h = {n: math.dist(positions[n], positions[target]) * scale if scale else 0.0 for n in graph.ids}
    opened, visited, steps = {source}, set(), []
    rank = {n: i for i, n in enumerate(graph.ids)}
    queue = [(h[source], rank[source], 0.0, source)]

    def add(title, description, iteration, kind, **kwargs):
        steps.append(Step(title, description, iteration, kind, d.copy(), p.copy(),
                          visited=tuple(n for n in graph.ids if n in visited),
                          frontier=tuple(sorted(opened, key=lambda n: (d[n] + h[n], rank[n]))), **kwargs))

    add("Inicialización", "Se inserta el nodo de inicio en la frontera. g[inicio] = 0.", 0, "init", current=source)
    iteration = 0
    while queue:
        _, _, queued_g, u = heapq.heappop(queue)
        if queued_g != d[u] or u in visited:
            continue
        iteration += 1
        opened.discard(u)
        visited.add(u)
        add(f"Selección {iteration} · nodo {u}", f"Se elige el menor {'f = g + h' if algorithm == 'A*' else 'costo d'}: "
            f"{number(d[u] + h[u])}.", iteration, "select", current=u)
        if u == target:
            add("Destino seleccionado", "El destino sale de la frontera con costo mínimo; termina la búsqueda.", iteration, "goal", current=u)
            break
        for edge in adjacency[u]:
            v, old, candidate = edge.target, d[edge.target], d[u] + edge.weight
            accepted = candidate < old
            if accepted:
                d[v], p[v], pe[v] = candidate, u, edge.id
                visited.discard(v)
                opened.add(v)
                heapq.heappush(queue, (candidate + h[v], rank[v], candidate, v))
            add(f"Evaluar {u} → {v}", f"Actualizar costo y predecesor de {v}." if accepted else
                "No mejora el costo actual; se conserva el predecesor.", iteration, "relax", current=u, edge_id=edge.id,
                updated=(v,) if accepted else (), accepted=accepted,
                comparison=f"¿{number(old)} > {number(d[u])} + ({number(edge.weight)}) = {number(candidate)}?")
    run = Run(algorithm, graph, source, target, steps, d.copy(), p.copy(), heuristic=h if algorithm == "A*" else {})
    if d[target] == math.inf:
        run.status = "unreachable"
    else:
        run.path, run.path_edges = _path(source, target, p, pe)
    run.note = (f"h(n) = distancia euclidiana(n, fin) × {number(scale)}. La escala min(w/longitud) garantiza "
                "una heurística consistente; con aristas de costo 0 puede convertirse en 0. " if algorithm == "A*" else "")
    run.note += "Al seleccionar el destino se detiene la búsqueda; los otros nodos sin cerrar conservan costos tentativos."
    add("Resultado", run.summary, iteration, "result", current=target if run.path else None)
    return run


def _floyd(graph: Graph, source: str, target: str) -> Run:
    ids, n = graph.ids, len(graph.nodes)
    index = {node: i for i, node in enumerate(ids)}
    d = [[math.inf] * n for _ in ids]
    nxt = [[None] * n for _ in ids]
    edge_for_pair = {}
    for i in range(n):
        d[i][i], nxt[i][i] = 0.0, ids[i]
    for edge in graph.edges:
        i, j = index[edge.source], index[edge.target]
        if edge.weight < d[i][j]:
            d[i][j], nxt[i][j] = edge.weight, edge.target
            edge_for_pair[(edge.source, edge.target)] = edge.id
    steps = []
    src = index[source]

    def add(title, description, iteration, kind, **kwargs):
        steps.append(Step(title, description, iteration, kind, dict(zip(ids, d[src])), dict.fromkeys(ids, None),
                          matrix=tuple(tuple(row) for row in d), routes=tuple(tuple(row) for row in nxt), **kwargs))

    add("Matrices iniciales D(0) y R(0)", "D contiene pesos directos, ∞ para pares sin arista y 0 en la diagonal salvo bucles negativos. "
        "R contiene el primer salto hacia cada destino.", 0, "init")
    for k, pivot in enumerate(ids):
        changes = []
        for i in range(n):
            for j in range(n):
                candidate = d[i][k] + d[k][j]
                if candidate < d[i][j]:
                    old = d[i][j]
                    d[i][j], nxt[i][j] = candidate, nxt[i][k]
                    changes.append((ids[i], ids[j], old, candidate, nxt[i][j]))
        add(f"Iteración {k + 1} · intermedio {pivot}",
            f"Se evalúa cada par (i,j) pasando por {pivot}. Se mejoraron {len(changes)} pares. "
            "La fila y columna del intermedio se resaltan; las celdas actualizadas aparecen en amarillo.",
            k + 1, "matrix", current=pivot, changes=tuple(changes),
            comparison=f"D[i,j] ← min(D[i,j], D[i,{pivot}] + D[{pivot},j])")
    negative_pivots = [k for k in range(n) if d[k][k] < 0]
    if negative_pivots:
        # Un par carece de mínimo solo si puede entrar al ciclo y salir hacia su destino.
        # Conservar la alcanzabilidad antes de sustituir las distancias por −∞.
        reachable = [[value != math.inf for value in row] for row in d]
        changes = []
        for i in range(n):
            for j in range(n):
                if any(reachable[i][k] and reachable[k][j] for k in negative_pivots):
                    changes.append((ids[i], ids[j], d[i][j], -math.inf, None))
                    d[i][j], nxt[i][j] = -math.inf, None
        add("Verificación de ciclos negativos", "D[k,k] < 0 identifica ciclos negativos. Los pares que pueden pasar "
            "por alguno de esos ciclos se marcan con −∞ y sin recorrido finito.", n, "check",
            updated=tuple(ids[j] for j in range(n) if d[src][j] == -math.inf), changes=tuple(changes),
            comparison="¿Existe un intermedio k con D[k,k] < 0 y caminos i → k → j?")
    run = Run("Floyd-Warshall", graph, source, target, steps, dict(zip(ids, d[src])), dict.fromkeys(ids, None))
    if d[src][index[target]] == -math.inf:
        run.status = "negative_cycle"
    elif d[src][index[target]] == math.inf:
        run.status = "unreachable"
    else:
        run.path = [source]
        while run.path[-1] != target:
            u = run.path[-1]
            v = nxt[index[u]][index[target]]
            if v is None or len(run.path) > n:
                raise RuntimeError("No se pudo reconstruir la matriz de recorridos.")
            run.path_edges.append(edge_for_pair[(u, v)])
            run.path.append(v)
    run.note = "R[i,j] indica el primer nodo después de i para llegar a j. "
    run.note += ("Se detectaron ciclos negativos: los pares afectados tienen distancia −∞ y ningún primer salto."
                 if negative_pivots else "La diagonal de D es 0; no se usa null.")
    add("Resultado", run.summary, n, "result")
    return run
