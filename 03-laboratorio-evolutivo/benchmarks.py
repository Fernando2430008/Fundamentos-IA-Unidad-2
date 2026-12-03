"""Funciones de prueba clásicas para optimización evolutiva."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
import numpy as np


@dataclass(frozen=True)
class BenchmarkFunction:
    """Define una función objetivo continua con su dominio, sentido y óptimo conocido."""

    key: str
    name: str
    func: Callable[[np.ndarray], float]
    bounds: tuple[float, float]
    default_dims: int
    maximize: bool
    known_optimum: float | None = None
    description: str = ""

    def evaluate_population(self, population_real: np.ndarray) -> np.ndarray:
        """Evalúa una matriz (pop_size, dims) y devuelve un vector 1D de valores objetivo."""
        return np.array([float(self.func(ind)) for ind in population_real], dtype=float)


def funcion_multimodal_base(x: np.ndarray) -> float:
    """Función multimodal 1D tomada del script base `algoritmosgeneticos.py` (maximización en [0, 1])."""
    val = float(x[0])
    return float(
        (np.sin(5.0 * np.pi * val) ** 6)
        * np.exp(-2.0 * np.log(2.0) * (val - (0.1 / 0.8)))
    )


def sphere(x: np.ndarray) -> float:
    """Función Sphere: f(x) = sum(x_i^2). Mínimo global 0 en el origen."""
    return float(np.sum(np.square(x)))


def rastrigin(x: np.ndarray) -> float:
    """Función Rastrigin: multimodal no convexa. Mínimo global 0 en el origen."""
    arr = np.asarray(x, dtype=float)
    n = arr.size
    return float(10.0 * n + np.sum(arr**2 - 10.0 * np.cos(2.0 * np.pi * arr)))


def ackley(x: np.ndarray) -> float:
    """Función Ackley: múltiples mínimos locales con mínimo global 0 en el origen."""
    arr = np.asarray(x, dtype=float)
    n = arr.size
    sum_sq = np.sum(arr**2)
    sum_cos = np.sum(np.cos(2.0 * np.pi * arr))
    term1 = -20.0 * np.exp(-0.2 * np.sqrt(sum_sq / n))
    term2 = -np.exp(sum_cos / n)
    return float(term1 + term2 + 20.0 + np.e)


BENCHMARKS: dict[str, BenchmarkFunction] = {
    "multimodal_base": BenchmarkFunction(
        key="multimodal_base",
        name="Multimodal Base (script original)",
        func=funcion_multimodal_base,
        bounds=(0.0, 1.0),
        default_dims=1,
        maximize=True,
        known_optimum=1.0,
        description="Función del script algoritmosgeneticos.py en [0, 1] con picos periódicos decrecientes.",
    ),
    "sphere": BenchmarkFunction(
        key="sphere",
        name="Sphere",
        func=sphere,
        bounds=(-5.12, 5.12),
        default_dims=5,
        maximize=False,
        known_optimum=0.0,
        description="Función convexa unimodal f(x) = sum(x_i^2); mínimo global 0 en (0,...,0).",
    ),
    "rastrigin": BenchmarkFunction(
        key="rastrigin",
        name="Rastrigin",
        func=rastrigin,
        bounds=(-5.12, 5.12),
        default_dims=5,
        maximize=False,
        known_optimum=0.0,
        description="Función altamente multimodal; mínimo global 0 en (0,...,0).",
    ),
    "ackley": BenchmarkFunction(
        key="ackley",
        name="Ackley",
        func=ackley,
        bounds=(-5.0, 5.0),
        default_dims=5,
        maximize=False,
        known_optimum=0.0,
        description="Superficie casi plana con muchos óptimos locales y embudo central en 0.",
    ),
}


def get_benchmark(key: str) -> BenchmarkFunction:
    if key not in BENCHMARKS:
        raise ValueError(f"Benchmark desconocido '{key}'. Opciones: {list(BENCHMARKS.keys())}")
    return BENCHMARKS[key]
