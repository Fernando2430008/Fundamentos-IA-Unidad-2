"""Módulo independiente para resolver el problema de las N-Reinas con Algoritmo Genético.

Representación por permutación de longitud N (un único reina por columna y por fila),
cruce OX (Order Crossover) o PMX (Partially Mapped Crossover), mutación por intercambio
(swap), selección por torneo, elitismo y visualización gráfica y ASCII del tablero final.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Sequence

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

CrossoverType = Literal["ox", "pmx"]


@dataclass
class NQueensConfig:
    """Configuración del algoritmo genético para las N-Reinas."""

    n: int = 8
    pop_size: int = 120
    generations: int = 500
    crossover: CrossoverType = "ox"
    p_crossover: float = 0.90
    p_mutation: float = 0.30
    tournament_k: int = 3
    elitism: int = 2
    seed: int | None = None


@dataclass
class NQueensResult:
    """Resultado de la búsqueda evolutiva para N-Reinas."""

    n: int
    solution: list[int]
    collisions: int
    solved: bool
    generations_used: int
    best_collisions_history: list[int] = field(default_factory=list)
    mean_collisions_history: list[float] = field(default_factory=list)
    diversity_history: list[float] = field(default_factory=list)


def count_diagonal_collisions(perm: Sequence[int]) -> int:
    """Cuenta pares de reinas que se atacan en diagonal en O(N)."""
    main_diag: dict[int, int] = {}
    anti_diag: dict[int, int] = {}
    for col, row in enumerate(perm):
        d1 = col - row
        d2 = col + row
        main_diag[d1] = main_diag.get(d1, 0) + 1
        anti_diag[d2] = anti_diag.get(d2, 0) + 1

    collisions = 0
    for cnt in main_diag.values():
        if cnt > 1:
            collisions += cnt * (cnt - 1) // 2
    for cnt in anti_diag.values():
        if cnt > 1:
            collisions += cnt * (cnt - 1) // 2
    return collisions


def is_valid_permutation(perm: Sequence[int], n: int) -> bool:
    return len(perm) == n and set(perm) == set(range(n))


def order_crossover(
    parent1: list[int], parent2: list[int], rng: np.random.Generator
) -> tuple[list[int], list[int]]:
    """Cruce de orden (OX) para permutaciones."""
    n = len(parent1)
    if n < 2:
        return list(parent1), list(parent2)
    a, b = sorted(int(x) for x in rng.choice(n, size=2, replace=False))

    def _build_child(p1: list[int], p2: list[int]) -> list[int]:
        child = [-1] * n
        child[a : b + 1] = p1[a : b + 1]
        used = set(child[a : b + 1])
        tail_order = [gene for gene in (p2[b + 1 :] + p2[: b + 1]) if gene not in used]
        idx = (b + 1) % n
        for gene in tail_order:
            while child[idx] != -1:
                idx = (idx + 1) % n
            child[idx] = gene
            idx = (idx + 1) % n
        return child

    return _build_child(parent1, parent2), _build_child(parent2, parent1)


def pmx_crossover(
    parent1: list[int], parent2: list[int], rng: np.random.Generator
) -> tuple[list[int], list[int]]:
    """Cruce parcialmente mapeado (PMX) para permutaciones."""
    n = len(parent1)
    if n < 2:
        return list(parent1), list(parent2)
    a, b = sorted(int(x) for x in rng.choice(n, size=2, replace=False))

    def _build_child(p1: list[int], p2: list[int]) -> list[int]:
        child = [-1] * n
        child[a : b + 1] = p1[a : b + 1]
        in_slice = set(child[a : b + 1])
        pos_in_p2 = {val: idx for idx, val in enumerate(p2)}

        for i in range(a, b + 1):
            val = p2[i]
            if val in in_slice:
                continue
            cur_idx = i
            while True:
                mapped_val = p1[cur_idx]
                target_idx = pos_in_p2[mapped_val]
                if child[target_idx] == -1:
                    child[target_idx] = val
                    break
                cur_idx = target_idx

        for i in range(n):
            if child[i] == -1:
                child[i] = p2[i]
        return child

    return _build_child(parent1, parent2), _build_child(parent2, parent1)


def swap_mutation(perm: list[int], rng: np.random.Generator) -> list[int]:
    """Mutación por intercambio de dos posiciones distintas."""
    n = len(perm)
    if n < 2:
        return list(perm)
    out = list(perm)
    i, j = (int(x) for x in rng.choice(n, size=2, replace=False))
    out[i], out[j] = out[j], out[i]
    return out


def _permutation_diversity(population: list[list[int]]) -> float:
    """Fracción promedio de posiciones distintas respecto a la solución modal o entre pares."""
    if len(population) <= 1:
        return 0.0
    arr = np.asarray(population, dtype=int)
    sample_size = min(30, len(population))
    subset = arr[:sample_size]
    diffs = 0.0
    pairs = 0
    for i in range(sample_size):
        for j in range(i + 1, sample_size):
            diffs += float(np.mean(subset[i] != subset[j]))
            pairs += 1
    return diffs / pairs if pairs else 0.0


def solve_n_queens(config: NQueensConfig | None = None) -> NQueensResult:
    """Resuelve el problema de las N-Reinas mediante Algoritmo Genético."""
    cfg = config or NQueensConfig()
    if cfg.n < 1:
        raise ValueError("N debe ser al menos 1.")

    rng = np.random.default_rng(cfg.seed)
    base = np.arange(cfg.n, dtype=int)
    population: list[list[int]] = [rng.permutation(base).tolist() for _ in range(cfg.pop_size)]

    best_history: list[int] = []
    mean_history: list[float] = []
    div_history: list[float] = []

    best_sol = list(population[0])
    best_col = count_diagonal_collisions(best_sol)

    cross_fn = order_crossover if cfg.crossover == "ox" else pmx_crossover
    elitism = max(0, min(cfg.elitism, cfg.pop_size))

    for gen in range(cfg.generations):
        collisions = [count_diagonal_collisions(ind) for ind in population]
        order = sorted(range(cfg.pop_size), key=lambda idx: collisions[idx])

        gen_best_idx = order[0]
        gen_best_col = collisions[gen_best_idx]
        if gen_best_col < best_col:
            best_col = gen_best_col
            best_sol = list(population[gen_best_idx])

        best_history.append(best_col)
        mean_history.append(float(np.mean(collisions)))
        div_history.append(_permutation_diversity(population))

        if best_col == 0:
            return NQueensResult(
                n=cfg.n,
                solution=best_sol,
                collisions=0,
                solved=True,
                generations_used=gen + 1,
                best_collisions_history=best_history,
                mean_collisions_history=mean_history,
                diversity_history=div_history,
            )

        # Selección por torneo
        k = max(2, min(cfg.tournament_k, cfg.pop_size))
        parents: list[list[int]] = []
        for _ in range(cfg.pop_size):
            candidates = rng.choice(cfg.pop_size, size=k, replace=False)
            winner = min(candidates, key=lambda idx: collisions[int(idx)])
            parents.append(population[int(winner)])

        # Cruce + mutación
        offspring: list[list[int]] = []
        for i in range(0, cfg.pop_size, 2):
            p1 = parents[i]
            p2 = parents[(i + 1) % cfg.pop_size]
            if rng.random() < cfg.p_crossover:
                c1, c2 = cross_fn(p1, p2, rng)
            else:
                c1, c2 = list(p1), list(p2)

            if rng.random() < cfg.p_mutation:
                c1 = swap_mutation(c1, rng)
            if rng.random() < cfg.p_mutation:
                c2 = swap_mutation(c2, rng)
            offspring.extend([c1, c2])

        next_pop = offspring[: cfg.pop_size]
        for e in range(elitism):
            next_pop[e] = list(population[order[e]])
        population = next_pop

    return NQueensResult(
        n=cfg.n,
        solution=best_sol,
        collisions=best_col,
        solved=(best_col == 0),
        generations_used=cfg.generations,
        best_collisions_history=best_history,
        mean_collisions_history=mean_history,
        diversity_history=div_history,
    )


def format_board_ascii(solution: Sequence[int]) -> str:
    """Renderiza el tablero de N-Reinas en ASCII ('Q' para reina, '.' para casilla vacía)."""
    n = len(solution)
    lines: list[str] = []
    for row in range(n):
        cells = ["Q" if solution[col] == row else "." for col in range(n)]
        lines.append(" ".join(cells))
    return "\n".join(lines)


def _colliding_columns(solution: Sequence[int]) -> set[int]:
    n = len(solution)
    bad: set[int] = set()
    for i in range(n):
        for j in range(i + 1, n):
            if abs(i - j) == abs(solution[i] - solution[j]):
                bad.add(i)
                bad.add(j)
    return bad


def plot_n_queens_board(
    result: NQueensResult,
    save_path: Path | str | None = None,
    show: bool = True,
) -> plt.Figure:
    """Dibuja el tablero final de N-Reinas y la evolución de colisiones."""
    n = result.n
    fig, (ax_board, ax_hist) = plt.subplots(1, 2, figsize=(11.5, 5.2))

    # Tablero de ajedrez
    for r in range(n):
        for c in range(n):
            light = (r + c) % 2 == 0
            color = "#f8fafc" if light else "#cbd5e1"
            ax_board.add_patch(
                patches.Rectangle((c, n - 1 - r), 1, 1, facecolor=color, edgecolor="#94a3b8", linewidth=0.5)
            )

    bad_cols = _colliding_columns(result.solution)
    for col, row in enumerate(result.solution):
        y = n - 1 - row
        q_color = "#dc2626" if col in bad_cols else "#1d4ed8"
        ax_board.add_patch(
            patches.Circle((col + 0.5, y + 0.5), 0.34, facecolor=q_color, edgecolor="#ffffff", linewidth=1.6, zorder=3)
        )
        ax_board.text(
            col + 0.5,
            y + 0.5,
            "Q",
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
            fontsize=max(7, min(14, int(130 / max(n, 4)))),
            zorder=4,
        )

    ax_board.set_xlim(0, n)
    ax_board.set_ylim(0, n)
    ax_board.set_aspect("equal")
    ax_board.set_xticks(np.arange(n) + 0.5)
    ax_board.set_xticklabels([str(i) for i in range(n)], fontsize=8)
    ax_board.set_yticks(np.arange(n) + 0.5)
    ax_board.set_yticklabels([str(n - 1 - i) for i in range(n)], fontsize=8)
    ax_board.set_title(
        f"Tablero {n}-Reinas | Colisiones: {result.collisions} "
        f"({'Solución óptima' if result.solved else 'Subóptima'})"
    )

    # Curva de colisiones y diversidad
    gens = list(range(len(result.best_collisions_history)))
    ax_hist.plot(gens, result.best_collisions_history, label="Mejores colisiones", color="#1d4ed8", linewidth=2)
    ax_hist.plot(gens, result.mean_collisions_history, label="Promedio colisiones", color="#f59e0b", linewidth=1.6)
    ax_hist.set_title("Convergencia de colisiones diagonales")
    ax_hist.set_xlabel("Generación")
    ax_hist.set_ylabel("Colisiones en diagonal")
    ax_hist.grid(True, linestyle="--", alpha=0.45)
    ax_hist.legend(loc="upper right", fontsize=8.5)

    ax_div = ax_hist.twinx()
    ax_div.plot(gens, result.diversity_history, label="Diversidad", color="#0f766e", linestyle=":", linewidth=1.6)
    ax_div.set_ylabel("Diversidad de permutaciones [0,1]", color="#0f766e")
    ax_div.set_ylim(0, 1.05)

    fig.tight_layout()
    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150)
    if show:
        plt.show()
    return fig


def build_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Solucionador genético para N-Reinas (permutaciones, OX/PMX, swap)."
    )
    parser.add_argument("--n", type=int, default=8, help="Número de reinas (ej. 8, 12).")
    parser.add_argument("--pop-size", type=int, default=120, help="Tamaño de población.")
    parser.add_argument("--generations", type=int, default=500, help="Máximo de generaciones.")
    parser.add_argument(
        "--crossover",
        choices=["ox", "pmx"],
        default="ox",
        help="Operador de cruce para permutaciones.",
    )
    parser.add_argument("--p-crossover", type=float, default=0.90, help="Probabilidad de cruce.")
    parser.add_argument("--p-mutation", type=float, default=0.30, help="Probabilidad de mutación swap.")
    parser.add_argument("--seed", type=int, default=42, help="Semilla aleatoria.")
    parser.add_argument("--save", type=Path, help="Ruta para guardar la figura PNG del tablero.")
    parser.add_argument("--no-show", action="store_true", help="No abrir ventana de Matplotlib.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_cli_parser().parse_args(list(argv) if argv is not None else None)
    cfg = NQueensConfig(
        n=args.n,
        pop_size=args.pop_size,
        generations=args.generations,
        crossover=args.crossover,
        p_crossover=args.p_crossover,
        p_mutation=args.p_mutation,
        seed=args.seed,
    )
    res = solve_n_queens(cfg)
    print(f"=== {res.n}-Reinas (Cruce {cfg.crossover.upper()}) ===")
    print(f"Resuelto: {'Sí' if res.solved else 'No'} | Colisiones: {res.collisions} | Generaciones: {res.generations_used}")
    print(f"Permutación (fila por columna): {res.solution}")
    print()
    print(format_board_ascii(res.solution))

    if args.save is not None or not args.no_show:
        plot_n_queens_board(res, save_path=args.save, show=not args.no_show)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
