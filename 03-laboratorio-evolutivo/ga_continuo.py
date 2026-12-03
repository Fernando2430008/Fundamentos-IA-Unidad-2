"""Algoritmo Genético continuo con representación binaria (base algoritmosgeneticos.py) y real.

Soporta:
  - Codificación binaria de precisión configurable (1D y n-D), ruleta o torneo,
    cruce en 1 punto, mutación bit a bit y elitismo.
  - Codificación real con cruce BLX-α o aritmético, mutación gaussiana, torneo o ruleta y elitismo.
  - Registro de convergencia (mejor fitness, promedio y desviación estándar) y diversidad poblacional.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import matplotlib.pyplot as plt
import numpy as np

from benchmarks import BenchmarkFunction, get_benchmark

Representation = Literal["binary", "real"]
SelectionMethod = Literal["roulette", "tournament"]
RealCrossover = Literal["blx_alpha", "arithmetic"]


@dataclass
class GAConfig:
    """Hiperparámetros del algoritmo genético para optimización continua."""

    representation: Representation = "binary"
    dims: int = 1
    bounds: tuple[float, float] = (0.0, 1.0)
    precision: float = 0.0001
    pop_size: int = 60
    generations: int = 80
    p_crossover: float = 0.85
    p_mutation: float = 0.01
    selection: SelectionMethod = "roulette"
    tournament_k: int = 3
    real_crossover: RealCrossover = "blx_alpha"
    blx_alpha: float = 0.5
    gaussian_sigma: float = 0.1
    elitism: int = 1
    maximize: bool = True
    seed: int | None = None


@dataclass(frozen=True)
class GenerationStats:
    """Métricas por generación para curvas de convergencia y diversidad."""

    generation: int
    best_fitness: float
    mean_fitness: float
    std_fitness: float
    diversity_phenotype: float
    diversity_genotypic: float | None = None


@dataclass
class GAResult:
    """Resultado completo de la ejecución del algoritmo genético."""

    config: GAConfig
    best_solution: np.ndarray
    best_fitness: float
    best_chromosome_binary: str | None
    final_population_real: np.ndarray
    final_fitness: np.ndarray
    history: list[GenerationStats] = field(default_factory=list)


def compute_chromosome_bits(xmin: float, xmax: float, precision: float) -> int:
    """Calcula la longitud l = ceil(log2(1 + (xmax - xmin) / precision)) por variable."""
    if precision <= 0:
        raise ValueError("La precisión debe ser estrictamente positiva.")
    if xmax <= xmin:
        raise ValueError("El límite superior debe ser mayor que el inferior.")
    return max(1, int(np.ceil(np.log2(1.0 + (xmax - xmin) / precision))))


def decode_binary_chromosome(
    chromosome: np.ndarray,
    dims: int,
    bits_per_var: int,
    bounds: tuple[float, float],
) -> np.ndarray:
    """Decodifica un cromosoma binario concatenado a un vector real en `dims` dimensiones."""
    xmin, xmax = bounds
    denom = float((2**bits_per_var) - 1)
    weights = 2.0 ** np.arange(bits_per_var - 1, -1, -1, dtype=np.float64)
    values = np.empty(dims, dtype=float)
    for d in range(dims):
        seg = chromosome[d * bits_per_var : (d + 1) * bits_per_var]
        integer_val = float(np.dot(seg, weights))
        values[d] = xmin + integer_val * ((xmax - xmin) / denom)
    return values


def decode_binary_population(
    population: np.ndarray,
    dims: int,
    bits_per_var: int,
    bounds: tuple[float, float],
) -> np.ndarray:
    """Decodifica toda una población binaria (pop_size, dims * bits_per_var) a reales."""
    xmin, xmax = bounds
    pop_size = population.shape[0]
    denom = float((2**bits_per_var) - 1)
    weights = 2.0 ** np.arange(bits_per_var - 1, -1, -1, dtype=np.float64)
    reshaped = population.reshape(pop_size, dims, bits_per_var)
    integers = reshaped @ weights
    return xmin + integers * ((xmax - xmin) / denom)


def phenotype_diversity(pop_real: np.ndarray) -> float:
    """Distancia euclidiana media de los individuos respecto al centroide poblacional."""
    if len(pop_real) <= 1:
        return 0.0
    centroid = np.mean(pop_real, axis=0)
    return float(np.mean(np.linalg.norm(pop_real - centroid, axis=1)))


def binary_hamming_diversity(pop_bin: np.ndarray) -> float:
    """Diversidad genotípica normalizada [0, 1] basada en entropía/varianza por bit."""
    if len(pop_bin) <= 1:
        return 0.0
    p = np.mean(pop_bin, axis=0)
    return float(np.mean(4.0 * p * (1.0 - p)))


def _selection_weights(fitness: np.ndarray, maximize: bool) -> np.ndarray:
    """Transforma valores objetivo en pesos positivos para selección por ruleta."""
    if maximize:
        offset = fitness - np.min(fitness) + 1e-9
    else:
        offset = np.max(fitness) - fitness + 1e-9
    total = float(np.sum(offset))
    if total <= 0.0 or not np.isfinite(total):
        return np.full(len(fitness), 1.0 / len(fitness))
    return offset / total


def _select_indices(
    fitness: np.ndarray,
    count: int,
    method: SelectionMethod,
    maximize: bool,
    tournament_k: int,
    rng: np.random.Generator,
) -> np.ndarray:
    pop_size = len(fitness)
    if method == "roulette":
        probs = _selection_weights(fitness, maximize=maximize)
        cum = np.cumsum(probs)
        r = rng.random(count)
        indices = np.searchsorted(cum, r)
        return np.clip(indices, 0, pop_size - 1)

    if method == "tournament":
        k = max(2, min(tournament_k, pop_size))
        selected = np.empty(count, dtype=int)
        for i in range(count):
            candidates = rng.integers(0, pop_size, size=k)
            cand_fit = fitness[candidates]
            winner = int(np.argmax(cand_fit) if maximize else np.argmin(cand_fit))
            selected[i] = candidates[winner]
        return selected

    raise ValueError(f"Método de selección desconocido: {method}")


def _crossover_binary_one_point(
    p1: np.ndarray, p2: np.ndarray, p_crossover: float, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    length = len(p1)
    if length > 1 and rng.random() < p_crossover:
        cut = int(rng.integers(1, length))
        c1 = np.concatenate([p1[:cut], p2[cut:]])
        c2 = np.concatenate([p2[:cut], p1[cut:]])
        return c1, c2
    return p1.copy(), p2.copy()


def _crossover_real(
    p1: np.ndarray,
    p2: np.ndarray,
    p_crossover: float,
    method: RealCrossover,
    blx_alpha: float,
    bounds: tuple[float, float],
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    if rng.random() >= p_crossover:
        return p1.copy(), p2.copy()

    xmin, xmax = bounds
    if method == "blx_alpha":
        lo = np.minimum(p1, p2)
        hi = np.maximum(p1, p2)
        span = hi - lo
        ext_lo = lo - blx_alpha * span
        ext_hi = hi + blx_alpha * span
        c1 = rng.uniform(ext_lo, ext_hi)
        c2 = rng.uniform(ext_lo, ext_hi)
        return np.clip(c1, xmin, xmax), np.clip(c2, xmin, xmax)

    if method == "arithmetic":
        alpha = rng.uniform(0.0, 1.0, size=p1.shape)
        c1 = alpha * p1 + (1.0 - alpha) * p2
        c2 = (1.0 - alpha) * p1 + alpha * p2
        return np.clip(c1, xmin, xmax), np.clip(c2, xmin, xmax)

    raise ValueError(f"Cruce real desconocido: {method}")


def run_ga(
    benchmark: BenchmarkFunction | str,
    config: GAConfig | None = None,
) -> GAResult:
    """Ejecuta el algoritmo genético (binario o real) sobre una función de prueba."""
    bench = get_benchmark(benchmark) if isinstance(benchmark, str) else benchmark
    cfg = config or GAConfig(
        dims=bench.default_dims,
        bounds=bench.bounds,
        maximize=bench.maximize,
    )

    rng = np.random.default_rng(cfg.seed)
    xmin, xmax = cfg.bounds
    width = xmax - xmin
    elitism = max(0, min(cfg.elitism, cfg.pop_size))

    bits_per_var = 0
    if cfg.representation == "binary":
        bits_per_var = compute_chromosome_bits(xmin, xmax, cfg.precision)
        chrom_len = cfg.dims * bits_per_var
        population = rng.integers(0, 2, size=(cfg.pop_size, chrom_len), dtype=np.int8)
    elif cfg.representation == "real":
        population = rng.uniform(xmin, xmax, size=(cfg.pop_size, cfg.dims))
    else:
        raise ValueError(f"Representación desconocida: {cfg.representation}")

    history: list[GenerationStats] = []
    best_ever_sol: np.ndarray | None = None
    best_ever_fit = -float("inf") if cfg.maximize else float("inf")
    best_ever_bin: np.ndarray | None = None

    for gen in range(cfg.generations):
        if cfg.representation == "binary":
            pop_real = decode_binary_population(
                population, cfg.dims, bits_per_var, cfg.bounds
            )
            geno_div = binary_hamming_diversity(population)
        else:
            pop_real = population
            geno_div = None

        fitness = bench.evaluate_population(pop_real)
        order = np.argsort(fitness)[::-1] if cfg.maximize else np.argsort(fitness)
        gen_best_idx = int(order[0])
        gen_best_fit = float(fitness[gen_best_idx])

        improved = (
            gen_best_fit > best_ever_fit
            if cfg.maximize
            else gen_best_fit < best_ever_fit
        )
        if best_ever_sol is None or improved:
            best_ever_fit = gen_best_fit
            best_ever_sol = pop_real[gen_best_idx].copy()
            if cfg.representation == "binary":
                best_ever_bin = population[gen_best_idx].copy()

        history.append(
            GenerationStats(
                generation=gen,
                best_fitness=gen_best_fit,
                mean_fitness=float(np.mean(fitness)),
                std_fitness=float(np.std(fitness)),
                diversity_phenotype=phenotype_diversity(pop_real),
                diversity_genotypic=geno_div,
            )
        )

        # Selección de padres
        selected_idx = _select_indices(
            fitness=fitness,
            count=cfg.pop_size,
            method=cfg.selection,
            maximize=cfg.maximize,
            tournament_k=cfg.tournament_k,
            rng=rng,
        )
        parents = population[selected_idx]

        # Reproducción y cruce
        offspring_list: list[np.ndarray] = []
        for i in range(0, cfg.pop_size, 2):
            p1 = parents[i]
            p2 = parents[(i + 1) % cfg.pop_size]
            if cfg.representation == "binary":
                c1, c2 = _crossover_binary_one_point(p1, p2, cfg.p_crossover, rng)
            else:
                c1, c2 = _crossover_real(
                    p1,
                    p2,
                    cfg.p_crossover,
                    cfg.real_crossover,
                    cfg.blx_alpha,
                    cfg.bounds,
                    rng,
                )
            offspring_list.extend([c1, c2])
        offspring = np.array(offspring_list[: cfg.pop_size])

        # Mutación
        if cfg.representation == "binary":
            mut_mask = rng.random(size=offspring.shape) < cfg.p_mutation
            offspring = np.where(mut_mask, 1 - offspring, offspring)
        else:
            mut_mask = rng.random(size=offspring.shape) < cfg.p_mutation
            noise = rng.normal(0.0, cfg.gaussian_sigma * width, size=offspring.shape)
            offspring = np.where(mut_mask, offspring + noise, offspring)
            offspring = np.clip(offspring, xmin, xmax)

        # Elitismo
        if elitism > 0:
            elite_indices = order[:elitism]
            offspring[:elitism] = population[elite_indices].copy()

        population = offspring

    # Evaluación final
    if cfg.representation == "binary":
        final_real = decode_binary_population(
            population, cfg.dims, bits_per_var, cfg.bounds
        )
    else:
        final_real = population.copy()

    final_fit = bench.evaluate_population(final_real)
    final_best_idx = int(np.argmax(final_fit) if cfg.maximize else np.argmin(final_fit))
    final_best_val = float(final_fit[final_best_idx])

    if (
        (cfg.maximize and final_best_val >= best_ever_fit)
        or (not cfg.maximize and final_best_val <= best_ever_fit)
    ):
        best_ever_fit = final_best_val
        best_ever_sol = final_real[final_best_idx].copy()
        if cfg.representation == "binary":
            best_ever_bin = population[final_best_idx].copy()

    best_bin_str = (
        "".join(map(str, best_ever_bin.tolist()))
        if best_ever_bin is not None
        else None
    )

    return GAResult(
        config=cfg,
        best_solution=best_ever_sol if best_ever_sol is not None else final_real[0],
        best_fitness=best_ever_fit,
        best_chromosome_binary=best_bin_str,
        final_population_real=final_real,
        final_fitness=final_fit,
        history=history,
    )


def plot_ga_results(
    result: GAResult,
    benchmark: BenchmarkFunction,
    save_path: Path | str | None = None,
    show: bool = True,
) -> plt.Figure:
    """Grafica convergencia (mejor y promedio), diversidad poblacional y (si es 1D) el paisaje."""
    gens = [h.generation for h in result.history]
    best_vals = np.array([h.best_fitness for h in result.history])
    mean_vals = np.array([h.mean_fitness for h in result.history])
    std_vals = np.array([h.std_fitness for h in result.history])
    div_phen = np.array([h.diversity_phenotype for h in result.history])

    is_1d = result.config.dims == 1
    ncols = 3 if is_1d else 2
    fig, axes = plt.subplots(1, ncols, figsize=(5.4 * ncols, 4.4))

    # 1) Convergencia
    ax_conv = axes[0]
    ax_conv.plot(gens, best_vals, label="Mejor fitness", color="#1d4ed8", linewidth=2)
    ax_conv.plot(gens, mean_vals, label="Promedio", color="#f59e0b", linewidth=1.6)
    ax_conv.fill_between(
        gens,
        mean_vals - std_vals,
        mean_vals + std_vals,
        color="#f59e0b",
        alpha=0.18,
        label="±1 desv. est.",
    )
    ax_conv.set_title(f"Convergencia — {benchmark.name} ({result.config.representation})")
    ax_conv.set_xlabel("Generación")
    ax_conv.set_ylabel("f(x)")
    ax_conv.grid(True, linestyle="--", alpha=0.45)
    ax_conv.legend(fontsize=8.5)

    # 2) Diversidad poblacional
    ax_div = axes[1]
    ax_div.plot(
        gens,
        div_phen,
        label="Diversidad fenotípica (dist. centroide)",
        color="#0f766e",
        linewidth=2,
    )
    if result.config.representation == "binary":
        div_geno = [h.diversity_genotypic or 0.0 for h in result.history]
        ax_div_r = ax_div.twinx()
        ax_div_r.plot(
            gens,
            div_geno,
            label="Diversidad genotípica (Hamming)",
            color="#9333ea",
            linestyle=":",
            linewidth=1.8,
        )
        ax_div_r.set_ylabel("Hamming normalizado [0,1]", color="#9333ea")
        ax_div_r.set_ylim(0, 1.05)
    ax_div.set_title("Diversidad poblacional")
    ax_div.set_xlabel("Generación")
    ax_div.set_ylabel("Distancia media al centroide")
    ax_div.grid(True, linestyle="--", alpha=0.45)
    ax_div.legend(loc="upper right", fontsize=8.5)

    # 3) Curva 1D cuando dims == 1
    if is_1d:
        ax_1d = axes[2]
        xmin, xmax = result.config.bounds
        xs = np.linspace(xmin, xmax, 800)
        ys = np.array([benchmark.func(np.array([v])) for v in xs])
        ax_1d.plot(xs, ys, color="#1f77b4", linewidth=2, label="f(x)")
        ax_1d.scatter(
            result.final_population_real[:, 0],
            result.final_fitness,
            color="#f97316",
            alpha=0.65,
            s=36,
            label="Población final",
        )
        ax_1d.scatter(
            [result.best_solution[0]],
            [result.best_fitness],
            color="#dc2626",
            marker="*",
            s=140,
            zorder=5,
            label=f"Mejor x={result.best_solution[0]:.4f}",
        )
        ax_1d.set_title("Distribución final en dominio 1D")
        ax_1d.set_xlabel("x")
        ax_1d.set_ylabel("f(x)")
        ax_1d.grid(True, linestyle="--", alpha=0.45)
        ax_1d.legend(fontsize=8.5)

    fig.tight_layout()
    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150)
    if show:
        plt.show()
    return fig


def plot_representation_comparison(
    results: dict[str, GAResult],
    benchmark: BenchmarkFunction,
    save_path: Path | str | None = None,
    show: bool = True,
) -> plt.Figure:
    """Compara convergencia y diversidad entre configuraciones (ej. Binario vs Real)."""
    fig, (ax_best, ax_mean, ax_div) = plt.subplots(1, 3, figsize=(15, 4.4))
    palette = ["#1d4ed8", "#059669", "#d97706", "#9333ea"]

    for idx, (label, res) in enumerate(results.items()):
        color = palette[idx % len(palette)]
        gens = [h.generation for h in res.history]
        ax_best.plot(gens, [h.best_fitness for h in res.history], label=label, color=color, linewidth=2)
        ax_mean.plot(gens, [h.mean_fitness for h in res.history], label=label, color=color, linewidth=1.8)
        ax_div.plot(gens, [h.diversity_phenotype for h in res.history], label=label, color=color, linewidth=1.8)

    ax_best.set_title(f"Mejor fitness — {benchmark.name}")
    ax_best.set_xlabel("Generación")
    ax_best.set_ylabel("Mejor f(x)")
    ax_best.grid(True, linestyle="--", alpha=0.45)
    ax_best.legend(fontsize=8.5)

    ax_mean.set_title("Fitness promedio poblacional")
    ax_mean.set_xlabel("Generación")
    ax_mean.set_ylabel("Media f(x)")
    ax_mean.grid(True, linestyle="--", alpha=0.45)
    ax_mean.legend(fontsize=8.5)

    ax_div.set_title("Diversidad fenotípica")
    ax_div.set_xlabel("Generación")
    ax_div.set_ylabel("Distancia media al centroide")
    ax_div.grid(True, linestyle="--", alpha=0.45)
    ax_div.legend(fontsize=8.5)

    fig.tight_layout()
    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150)
    if show:
        plt.show()
    return fig
