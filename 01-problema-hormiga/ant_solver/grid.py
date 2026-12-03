"""Modelo de cuadrícula 2D, tipos de terreno y mapas predefinidos para el problema de la hormiga."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import random
from typing import Iterable

Coord = tuple[int, int]


class Terrain(Enum):
    """Tipos de celda en el tablero con su símbolo ASCII, nombre y costo de entrada."""

    WALL = ("#", "Pared", float("inf"))
    PLAIN = (".", "Llanura", 1.0)
    GRASS = (",", "Pasto", 2.0)
    SAND = (":", "Arena", 3.0)
    MUD = ("~", "Lodo", 5.0)

    def __init__(self, symbol: str, label: str, cost: float) -> None:
        self.symbol = symbol
        self.label = label
        self.cost = cost

    @property
    def is_walkable(self) -> bool:
        return self is not Terrain.WALL


SYMBOL_TO_TERRAIN: dict[str, Terrain] = {t.symbol: t for t in Terrain}


@dataclass
class GridMap:
    """Representa una cuadrícula 2D con obstáculos, terrenos ponderados, inicio, alimentos y meta."""

    rows: int
    cols: int
    terrains: list[list[Terrain]]
    start: Coord
    goal: Coord
    foods: list[Coord] = field(default_factory=list)
    name: str = "Mapa personalizado"
    description: str = ""

    def __post_init__(self) -> None:
        if self.rows <= 0 or self.cols <= 0:
            raise ValueError("Las dimensiones del mapa deben ser positivas.")
        if len(self.terrains) != self.rows or any(len(r) != self.cols for r in self.terrains):
            raise ValueError("La matriz de terrenos no coincide con las dimensiones indicadas.")
        self._validate_coord(self.start, "inicio")
        self._validate_coord(self.goal, "meta")
        if not self.is_walkable(self.start):
            raise ValueError("La celda de inicio no puede ser una pared.")
        if not self.is_walkable(self.goal):
            raise ValueError("La celda meta no puede ser una pared.")

        seen_foods: list[Coord] = []
        for food in self.foods:
            self._validate_coord(food, "alimento")
            if not self.is_walkable(food):
                raise ValueError(f"El alimento en {food} no puede ubicarse sobre una pared.")
            if food not in seen_foods:
                seen_foods.append(food)
        self.foods = seen_foods

    def _validate_coord(self, coord: Coord, label: str) -> None:
        r, c = coord
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            raise ValueError(f"La coordenada de {label} {coord} está fuera del mapa.")

    def in_bounds(self, coord: Coord) -> bool:
        r, c = coord
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_walkable(self, coord: Coord) -> bool:
        r, c = coord
        return self.in_bounds(coord) and self.terrains[r][c].is_walkable

    def terrain_at(self, coord: Coord) -> Terrain:
        r, c = coord
        return self.terrains[r][c]

    def cell_cost(self, coord: Coord) -> float:
        return self.terrain_at(coord).cost

    def min_step_cost(self) -> float:
        """Costo mínimo positivo entre todas las celdas transitables (cota inferior admisible)."""
        costs = [
            cell.cost
            for row in self.terrains
            for cell in row
            if cell.is_walkable
        ]
        return min(costs) if costs else 1.0

    def neighbors(self, coord: Coord) -> Iterable[Coord]:
        """Devuelve los vecinos cardinales transitables en orden N, E, S, O."""
        r, c = coord
        for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):
            nxt = (r + dr, c + dc)
            if self.is_walkable(nxt):
                yield nxt

    def food_index_map(self) -> dict[Coord, int]:
        return {coord: idx for idx, coord in enumerate(self.foods)}

    def to_ascii(self, path: list[Coord] | None = None, explored: set[Coord] | None = None) -> str:
        """Renderiza el mapa en formato ASCII legible para consola."""
        path_set = set(path) if path else set()
        explored_set = explored or set()
        food_set = set(self.foods)
        lines: list[str] = []
        for r in range(self.rows):
            chars: list[str] = []
            for c in range(self.cols):
                pos = (r, c)
                if pos == self.start:
                    chars.append("S")
                elif pos == self.goal:
                    chars.append("G")
                elif pos in food_set:
                    chars.append("F")
                elif pos in path_set:
                    chars.append("*")
                elif pos in explored_set:
                    chars.append("o")
                else:
                    chars.append(self.terrains[r][c].symbol)
            lines.append(" ".join(chars))
        return "\n".join(lines)

    def copy(self) -> GridMap:
        return GridMap(
            rows=self.rows,
            cols=self.cols,
            terrains=[row[:] for row in self.terrains],
            start=self.start,
            goal=self.goal,
            foods=list(self.foods),
            name=self.name,
            description=self.description,
        )


def parse_ascii_map(text: str, name: str = "Mapa ASCII", description: str = "") -> GridMap:
    """Construye un GridMap a partir de una representación ASCII.

    Símbolos admitidos:
      `#` pared, `.` llanura (1), `,` pasto (2), `:` arena (3), `~` lodo (5),
      `S` inicio (sobre llanura), `G` meta (sobre llanura), `F` alimento (sobre llanura).
    """
    raw_lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    if not raw_lines:
        raise ValueError("El mapa ASCII está vacío.")

    # Permite mapas con o sin espacios separadores entre columnas.
    rows_tokens: list[list[str]] = []
    for line in raw_lines:
        if " " in line:
            tokens = [tok for tok in line.split() if tok]
        else:
            tokens = list(line)
        rows_tokens.append(tokens)

    cols = len(rows_tokens[0])
    if cols == 0 or any(len(row) != cols for row in rows_tokens):
        raise ValueError("Todas las filas del mapa ASCII deben tener la misma longitud.")

    terrains: list[list[Terrain]] = []
    start: Coord | None = None
    goal: Coord | None = None
    foods: list[Coord] = []

    for r, row in enumerate(rows_tokens):
        terrain_row: list[Terrain] = []
        for c, ch in enumerate(row):
            if ch == "S":
                if start is not None:
                    raise ValueError("El mapa solo puede contener un punto de inicio 'S'.")
                start = (r, c)
                terrain_row.append(Terrain.PLAIN)
            elif ch == "G":
                if goal is not None:
                    raise ValueError("El mapa solo puede contener una celda meta 'G'.")
                goal = (r, c)
                terrain_row.append(Terrain.PLAIN)
            elif ch == "F":
                foods.append((r, c))
                terrain_row.append(Terrain.PLAIN)
            elif ch in SYMBOL_TO_TERRAIN:
                terrain_row.append(SYMBOL_TO_TERRAIN[ch])
            else:
                raise ValueError(f"Símbolo desconocido '{ch}' en ({r}, {c}).")
        terrains.append(terrain_row)

    if start is None:
        raise ValueError("El mapa debe incluir una celda de inicio 'S'.")
    if goal is None:
        raise ValueError("El mapa debe incluir una celda meta 'G'.")

    return GridMap(
        rows=len(rows_tokens),
        cols=cols,
        terrains=terrains,
        start=start,
        goal=goal,
        foods=foods,
        name=name,
        description=description,
    )


def create_preset_maps() -> dict[str, GridMap]:
    """Devuelve escenarios didácticos listos para explorar y comparar algoritmos."""
    presets: dict[str, GridMap] = {}

    presets["terrenos_variables"] = parse_ascii_map(
        """
        . . . . . # . . . .
        . ~ ~ ~ . # . , , .
        S ~ ~ ~ F . , , F .
        . ~ ~ ~ . # . : : .
        . . . , . # . : . .
        # # . , . . . : # .
        . . . , # ~ ~ : . .
        . F , , # ~ ~ . . G
        . . . . . . . . . .
        """,
        name="Terrenos variables (BFS vs Dijkstra vs A*)",
        description="Muestra cómo BFS toma el camino más corto en pasos atravesando lodo (costo 5), "
        "mientras Dijkstra y A* rodean el pantano para minimizar el costo total.",
    )

    presets["laberinto_alimentos"] = parse_ascii_map(
        """
        S . # . . . F # . . . .
        # . # . # # . # . # # .
        . . . . # . . . . # . .
        . # # # # . # # . # . #
        . . F . . . # F . . . .
        # # . # # . # # # # . #
        . . . # . . . . . # . .
        . # . # . # # # . # . #
        . # . . . # F . . . . G
        """,
        name="Laberinto con 4 alimentos",
        description="Cuatro alimentos distribuidos en cámaras conectadas; la hormiga decide el orden óptimo.",
    )

    presets["jardin_abierto"] = parse_ascii_map(
        """
        . . . . . . . . . . . .
        . , , . . # . . : : . .
        . , F , . # . F : ~ ~ .
        S , , . . . . . : ~ . .
        . . . # # # . . . ~ . .
        . . . . . . . , , , . .
        . : : : . # . , F , . G
        . . F : . # . . , . . .
        . . . . . . . . . . . .
        """,
        name="Jardín abierto (eficiencia de A*)",
        description="Espacio amplio con obstáculos parciales y terrenos mixtos para observar la reducción de nodos expandidos en A*.",
    )

    return presets


def generate_random_map(
    rows: int = 10,
    cols: int = 12,
    num_foods: int = 3,
    wall_prob: float = 0.2,
    seed: int | None = None,
) -> GridMap:
    """Genera un mapa aleatorio garantizando que los terrenos sean transitables en inicio, alimentos y meta."""
    rng = random.Random(seed)
    weighted_terrains = [
        Terrain.PLAIN,
        Terrain.PLAIN,
        Terrain.PLAIN,
        Terrain.GRASS,
        Terrain.GRASS,
        Terrain.SAND,
        Terrain.MUD,
    ]

    terrains: list[list[Terrain]] = []
    for _ in range(rows):
        row = [
            Terrain.WALL if rng.random() < wall_prob else rng.choice(weighted_terrains)
            for _ in range(cols)
        ]
        terrains.append(row)

    all_cells = [(r, c) for r in range(rows) for c in range(cols)]
    rng.shuffle(all_cells)
    needed = 2 + min(num_foods, max(0, rows * cols - 2))
    chosen = all_cells[:needed]
    start = chosen[0]
    goal = chosen[1]
    foods = chosen[2:]

    for pos in chosen:
        r, c = pos
        if not terrains[r][c].is_walkable:
            terrains[r][c] = Terrain.PLAIN

    return GridMap(
        rows=rows,
        cols=cols,
        terrains=terrains,
        start=start,
        goal=goal,
        foods=foods,
        name="Mapa aleatorio",
        description="Escenario generado aleatoriamente con terrenos ponderados.",
    )
