"""Regresión simbólica por programación genética sobre árboles de expresiones.

La aptitud se calcula sobre TODAS las observaciones. Las operaciones fuera del
dominio reciben infinito; no se sustituyen divisores ni se descartan puntos.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, replace
import math
from pathlib import Path
import random
from typing import Callable

from .csv_data import Dataset, compare_dataset
from .engine import DomainPolicy, ExpressionError, Node, infix, parse_expression, traversal, tree_height, variables
from .operations import BY_KEY


@dataclass(frozen=True)
class EvolutionConfig:
    population: int = 70
    generations: int = 80
    max_height: int = 6
    tournament: int = 3
    elites: int = 2
    crossover: float = .8
    mutation: float = .3
    seed: int = 42
    operations: tuple[str, ...] = ("+", "-", "*", "^", "sin", "cos")
    metric: str = "mse"
    normalization: str = "energy"
    protected: bool = True

    def validate(self):
        for name, low, high in (("population", 4, 300), ("generations", 1, 1000), ("max_height", 1, 15),
                                ("tournament", 2, self.population), ("elites", 1, self.population - 1), ("seed", 0, 2147483647)):
            value = getattr(self, name)
            if type(value) is not int or not low <= value <= high:
                raise ExpressionError(f"{name}: se requiere un entero entre {low} y {high}.")
        if not self.operations or any(key not in BY_KEY for key in self.operations):
            raise ExpressionError("Selecciona al menos una operación válida para la evolución.")
        if self.metric not in ("mse", "nmse", "rmse") or self.normalization not in ("energy", "variance"):
            raise ExpressionError("Métrica o normalización inválida.")
        if not all(math.isfinite(value) and 0 <= value <= 1 for value in (self.crossover, self.mutation)):
            raise ExpressionError("Las probabilidades deben estar entre 0 y 1.")


@dataclass(frozen=True)
class Individual:
    id: int
    root: Node
    origin: str
    parents: tuple[int, ...] = ()
    fitness: float = math.inf
    mse: float = math.inf
    nmse: float | None = None
    rmse: float = math.inf
    r2: float | None = None

    @property
    def expression(self): return infix(self.root)


@dataclass(frozen=True)
class Generation:
    index: int
    population: tuple[Individual, ...]
    evaluated: int
    selected: int = 0
    crossed: int = 0
    mutated: int = 0
    elites: int = 0
    population_count: int = 0
    valid_count: int = -1

    @property
    def best(self): return self.population[0]

    @property
    def valid(self): return self.valid_count if self.valid_count >= 0 else sum(math.isfinite(item.fitness) for item in self.population)

    @property
    def mean(self):
        values = [item.fitness for item in self.population if math.isfinite(item.fitness)]
        return sum(value / len(values) for value in values) if values else math.inf


class EvolutionCancelled(Exception):
    pass


def paths(root: Node, path=()):
    yield path, root
    for index, child in enumerate(root.children):
        yield from paths(child, (*path, index))


def replace_subtree(root: Node, path: tuple[int, ...], subtree: Node) -> Node:
    if not path: return subtree
    children = list(root.children)
    children[path[0]] = replace_subtree(children[path[0]], path[1:], subtree)
    return replace(root, children=tuple(children))


class SymbolicRegressor:
    def __init__(self, dataset: Dataset, config: EvolutionConfig, initial: Node | None = None):
        config.validate()
        self.dataset, self.config = dataset, config
        self.rng = random.Random(config.seed)
        self.next_id = 0
        self.initial = self.normalize(initial) if initial is not None else None
        if initial is not None and (variables(initial) not in ([], ["x"]) or any(
                node.children and node.value not in (*config.operations, "neg", "pos") for node in traversal(initial))):
            raise ExpressionError("La fórmula inicial debe usar solo x y las operaciones seleccionadas.")
        if initial is not None and self.initial is None:
            raise ExpressionError("La fórmula inicial supera la altura o los límites del árbol.")
        if config.metric == "nmse":
            score = compare_dataset(parse_expression("0"), dataset, {}, normalization=config.normalization)
            if score.nmse is None: raise ExpressionError("NMSE no está definida para estos datos. Selecciona MSE o RMSE.")

    def normalize(self, root):
        if root is None: return None
        try:
            # Reasigna IDs y verifica también los límites de tamaño y sintaxis.
            return parse_expression(infix(root), max_height=self.config.max_height)
        except ExpressionError:
            return None

    def random_tree(self, height=None):
        remaining = height or self.config.max_height
        def build(level, budget):
            if level <= 1 or budget <= 2 or self.rng.random() < .30:
                if self.rng.random() < .45: return Node(0, "variable", "x")
                # Terminales positivos; el signo puede producirse mediante resta.
                value = self.rng.choice([0, 1, 2, 3, self.rng.uniform(0, 12)])
                return Node(0, "number", f"{value:.6g}")
            op = BY_KEY[self.rng.choice(self.config.operations)]
            left = build(level - 1, (budget - 1) // op.arity)
            if op.arity == 1: return Node(0, "function", op.key, (left,))
            right = (Node(0, "number", str(self.rng.choice([2, 3, 4]))) if op.key == "^" and self.rng.random() < .8
                     else build(level - 1, (budget - 1) // 2))
            return Node(0, "operator", op.key, (left, right))
        for _ in range(20):
            candidate = self.normalize(build(remaining, 95))
            if candidate is not None: return candidate
        return parse_expression("x")

    def individual(self, root, origin, parents=()):
        self.next_id += 1
        return Individual(self.next_id, root, origin, parents)

    def evaluate(self, item):
        try:
            score = compare_dataset(item.root, self.dataset, {}, "x", DomainPolicy(self.config.protected), self.config.normalization)
            fitness = getattr(score, self.config.metric)
            return replace(item, fitness=fitness if fitness is not None else math.inf, mse=score.mse,
                           nmse=score.nmse, rmse=score.rmse, r2=score.r2)
        except (ExpressionError, OverflowError, FloatingPointError):
            return item

    @staticmethod
    def rank(item): return (item.fitness, len(traversal(item.root)), item.id)

    def tournament(self, population):
        return min(self.rng.sample(population, self.config.tournament), key=self.rank)

    def cross(self, first, second):
        for _ in range(12):
            path, _ = self.rng.choice(list(paths(first)))
            _, branch = self.rng.choice(list(paths(second)))
            root = self.normalize(replace_subtree(first, path, branch))
            if root is not None: return root, infix(root) != infix(first)
        return first, False

    def mutate(self, root):
        all_paths = list(paths(root))
        constants = [(path, node) for path, node in all_paths if node.kind == "number"]
        for _ in range(12):
            if constants and self.rng.random() < .6:
                path, node = self.rng.choice(constants)
                value = float(node.value)
                changed = value + self.rng.gauss(0, max(abs(value) * .15, .15))
                branch = parse_expression(f"{changed:.8g}")
            else:
                path, _ = self.rng.choice(all_paths)
                branch = self.random_tree(max(1, self.config.max_height - len(path)))
            candidate = self.normalize(replace_subtree(root, path, branch))
            if candidate is not None: return candidate, infix(candidate) != infix(root)
        return root, False

    def run(self, on_generation: Callable[[Generation], None], checkpoint=lambda: None, phase=lambda _: None):
        """Publica únicamente generaciones completas, incluida la población inicial (0)."""
        phase("Población inicial → evaluación")
        population = []
        for index in range(self.config.population):
            checkpoint()
            root = self.initial if index == 0 and self.initial is not None else self.random_tree(self.rng.randint(1, self.config.max_height))
            population.append(self.evaluate(self.individual(root, "Semilla explícita" if index == 0 and self.initial else "Aleatorio")))
        population.sort(key=self.rank)
        snapshot = Generation(0, tuple(population), len(population))
        on_generation(snapshot)
        for generation in range(1, self.config.generations + 1):
            checkpoint()
            phase(f"Generación {generation}: selección → cruce / mutación → evaluación")
            new = [self.individual(item.root, "Élite", (item.id,)) for item in population[:self.config.elites]]
            selected = crossed = mutated = 0
            while len(new) < self.config.population:
                checkpoint()
                parent = self.tournament(population)
                selected += 1
                root, parents, origin = parent.root, (parent.id,), "Copia"
                if self.rng.random() < self.config.crossover:
                    other = self.tournament(population)
                    selected += 1
                    root, changed = self.cross(root, other.root)
                    parents = (parent.id, other.id)
                    if changed: crossed += 1; origin = "Cruce"
                if self.rng.random() < self.config.mutation:
                    root, changed = self.mutate(root)
                    if changed: mutated += 1; origin = "Mutación" if origin == "Copia" else origin + " + mutación"
                new.append(self.individual(root, origin, parents))
            population = []
            for item in new:
                checkpoint()
                population.append(self.evaluate(item))
            population.sort(key=self.rank)
            snapshot = Generation(generation, tuple(population), len(population), selected, crossed, mutated, self.config.elites)
            on_generation(snapshot)
        return snapshot


def write_evolution_csv(path: str | Path, history: list[Generation], config: EvolutionConfig):
    if not history: raise ExpressionError("Todavía no hay generaciones para exportar.")
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["generacion", "formula_elite", "aptitud", "metrica", "mse", "nmse", "rmse", "r2", "validos",
                         "poblacion", "evaluados", "selecciones", "cruces", "mutaciones", "elites", "semilla", "normalizacion_nmse"])
        for generation in history:
            best = generation.best
            writer.writerow([generation.index, best.expression, best.fitness, config.metric, best.mse, best.nmse,
                             best.rmse, best.r2, generation.valid, generation.population_count or len(generation.population), generation.evaluated,
                             generation.selected, generation.crossed, generation.mutated, generation.elites, config.seed, config.normalization])
