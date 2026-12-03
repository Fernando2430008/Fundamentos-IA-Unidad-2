from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from uuid import uuid4


def _valid_text(value, max_length):
    # Los mismos identificadores se usan como etiquetas y texto en XML de Excel.
    return (isinstance(value, str) and bool(value.strip()) and len(value) <= max_length
            and not any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f
                        or 0xd800 <= ord(c) <= 0xdfff or ord(c) in (0xfffe, 0xffff) for c in value))


def _finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


@dataclass
class Node:
    id: str
    x: float
    y: float


@dataclass
class Edge:
    source: str
    target: str
    weight: float
    id: str = field(default_factory=lambda: uuid4().hex[:12])
    curve: float = 0.0
    label_t: float = 0.5


@dataclass
class Graph:
    nodes: list[Node]
    edges: list[Edge]
    name: str = "Mi grafo"

    @property
    def ids(self) -> list[str]:
        return [node.id for node in self.nodes]

    def validate(self):
        if not self.nodes:
            raise ValueError("Agrega al menos un nodo al grafo.")
        if len(self.nodes) > 100 or len(self.edges) > 2000:
            raise ValueError("El modo didáctico admite hasta 100 nodos y 2000 aristas.")
        ids = self.ids
        if not _valid_text(self.name, 256):
            raise ValueError("El nombre del grafo debe tener entre 1 y 256 caracteres sin caracteres de control.")
        if any(not _valid_text(n, 24) for n in ids):
            raise ValueError("Los nombres de nodos deben tener entre 1 y 24 caracteres sin caracteres de control.")
        if len(set(ids)) != len(ids):
            raise ValueError("Los nombres de los nodos deben ser únicos.")
        if any(not _finite_number(n.x) or not _finite_number(n.y) for n in self.nodes):
            raise ValueError("Las posiciones deben ser números finitos.")
        if any(abs(n.x) > 1_000_000_000 or abs(n.y) > 1_000_000_000 for n in self.nodes):
            raise ValueError("Las posiciones deben estar entre −1 000 000 000 y 1 000 000 000.")
        if any(not _valid_text(e.id, 128) for e in self.edges):
            raise ValueError("Los identificadores de arista deben tener entre 1 y 128 caracteres sin caracteres de control.")
        if len({e.id for e in self.edges}) != len(self.edges):
            raise ValueError("Cada arista debe tener un identificador único.")
        for e in self.edges:
            if e.source not in ids or e.target not in ids:
                raise ValueError(f"La arista {e.source} → {e.target} contiene un nodo inexistente.")
            if not _finite_number(e.weight) or not _finite_number(e.curve):
                raise ValueError("Los pesos y las curvaturas deben ser números finitos.")
            if abs(e.curve) > 1_000_000_000:
                raise ValueError("La curvatura debe estar entre −1 000 000 000 y 1 000 000 000.")
            if not _finite_number(e.label_t) or not 0 <= e.label_t <= 1:
                raise ValueError("La posición de la etiqueta de peso debe estar entre 0 y 1.")
            if abs(e.weight) > 1_000_000_000:
                raise ValueError("El peso máximo en valor absoluto es 1 000 000 000.")

    def copy(self, positive: bool = False) -> Graph:
        return Graph([replace(n) for n in self.nodes],
                     [replace(e, weight=abs(e.weight) if positive else e.weight) for e in self.edges], self.name)

    def rename(self, old: str, new: str):
        if not isinstance(new, str):
            raise ValueError("El nombre debe ser texto.")
        new = new.strip()
        if not _valid_text(new, 24):
            raise ValueError("El nombre debe tener entre 1 y 24 caracteres sin caracteres de control.")
        if new != old and new in self.ids:
            raise ValueError("Ya existe un nodo con ese nombre.")
        node = next((n for n in self.nodes if n.id == old), None)
        if node is None:
            raise ValueError("El nodo que quieres renombrar no existe.")
        node.id = new
        for e in self.edges:
            if e.source == old:
                e.source = new
            if e.target == old:
                e.target = new

    def remove_node(self, node_id: str):
        self.nodes = [n for n in self.nodes if n.id != node_id]
        self.edges = [e for e in self.edges if node_id not in (e.source, e.target)]

    def save(self, path: str | Path):
        self.validate()
        Path(path).write_text(json.dumps({"version": 1, "name": self.name,
                                         "nodes": [asdict(n) for n in self.nodes],
                                         "edges": [asdict(e) for e in self.edges]},
                                        ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> Graph:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise TypeError("El documento debe ser un objeto JSON.")
            if type(data.get("version")) is not int or data["version"] != 1:
                raise ValueError("Versión de archivo no compatible.")
            if not isinstance(data["nodes"], list) or not isinstance(data["edges"], list):
                raise TypeError("Los nodos y las aristas deben ser listas.")
            if any(not isinstance(item, dict) for item in data["nodes"] + data["edges"]):
                raise TypeError("Los nodos y las aristas deben ser objetos JSON.")
            # No convertir null/bool a texto o número: se perdería la validación.
            graph = cls([Node(n["id"], n["x"], n["y"]) for n in data["nodes"]],
                        [Edge(e["source"], e["target"], e["weight"],
                              e["id"], e.get("curve", 0), e.get("label_t", .5)) for e in data["edges"]],
                        data.get("name", "Mi grafo"))
            graph.validate()
            return graph
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError("El archivo no contiene un grafo válido de Graph Explorer.") from exc


def default_graph() -> Graph:
    # Coordenadas medidas sobre la imagen suministrada de 1600 x 977 px.
    positions = [
        ("29", 61, 123), ("7", 280, 123), ("21", 61, 285), ("24", 61, 532),
        ("11", 218, 413), ("14", 353, 415), ("6", 532, 285), ("9", 532, 418),
        ("10", 358, 613), ("27", 335, 787), ("4", 543, 760), ("18", 650, 760),
        ("666", 757, 917), ("13", 935, 913), ("12", 811, 640), ("8", 672, 457),
        ("15", 784, 285), ("1", 986, 457), ("0", 986, 173), ("44", 1143, 117),
        ("3", 1143, 285), ("2", 1143, 457), ("23", 1036, 581), ("16", 1042, 789),
        ("17", 1187, 659), ("69", 1333, 457), ("5", 1333, 247),
        ("20", 1495, 336), ("25", 1495, 537), ("70", 1423, 720),
    ]
    arcs = [
        ("29", "7", 5), ("21", "29", 3), ("24", "21", 2), ("11", "21", -2),
        ("7", "11", 5), ("7", "14", 3), ("11", "14", 9), ("11", "24", -7),
        ("10", "11", 7), ("10", "14", 9), ("14", "4", 8), ("6", "14", 5),
        ("6", "9", -7), ("9", "14", 5), ("9", "10", -3), ("10", "27", 9),
        ("10", "4", 6), ("27", "4", 3), ("27", "666", 1), ("4", "18", 5),
        ("4", "8", 15), ("18", "12", 4), ("18", "666", 6), ("666", "12", 7),
        ("666", "13", -777), ("13", "12", 9), ("13", "16", 3),
        ("12", "16", 16), ("12", "16", 3), ("16", "12", 3),
        ("16", "17", 7), ("17", "70", 6), ("70", "69", 8), ("25", "70", 17),
        ("69", "25", 6), ("20", "25", 7), ("69", "20", 3), ("5", "20", -2),
        ("69", "5", 3), ("3", "5", 2), ("44", "5", 69), ("44", "3", 80),
        ("2", "3", 9), ("3", "69", -6), ("2", "69", 11), ("17", "2", 5),
        ("17", "69", 4), ("23", "2", 3), ("1", "23", 7), ("23", "16", -11),
        ("1", "12", 7), ("8", "12", 9), ("1", "8", 7), ("15", "8", 2),
        ("15", "1", 8), ("15", "6", 3), ("6", "8", 4), ("10", "1", 5),
        ("1", "2", 3), ("1", "0", 2), ("0", "15", 8), ("0", "44", 70),
        ("1", "7", 20), ("6", "7", 10),
    ]
    edges = [Edge(u, v, w, f"e{i:03d}") for i, (u, v, w) in enumerate(arcs)]
    # Dos arcos paralelos 12->16 y el arco inverso comparten la curva inferior.
    for edge in edges:
        if (edge.source, edge.target) == ("1", "7"):
            edge.label_t = .62
        if (edge.source, edge.target, edge.weight) == ("12", "16", 16):
            edge.curve = -53
        elif (edge.source, edge.target) == ("12", "16"):
            edge.curve = 28
        elif (edge.source, edge.target) == ("16", "12"):
            edge.curve = -28
    return Graph([Node(*p) for p in positions], edges, "Grafo de referencia")
