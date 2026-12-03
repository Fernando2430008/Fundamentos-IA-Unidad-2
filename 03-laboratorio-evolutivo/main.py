"""Punto de entrada CLI del Laboratorio Evolutivo."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Sequence

from benchmarks import BENCHMARKS, get_benchmark
from ga_continuo import (
    GAConfig,
    plot_ga_results,
    plot_representation_comparison,
    run_ga,
)
from n_reinas_ga import NQueensConfig, format_board_ascii, plot_n_queens_board, solve_n_queens


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Laboratorio Evolutivo: AG Binario, AG Real (BLX-α / Aritmético) y N-Reinas."
    )
    parser.add_argument(
        "--mode",
        choices=["single", "compare", "nreinas"],
        default="compare",
        help="Modo de ejecución: single, compare (Binario vs Real) o nreinas.",
    )
    parser.add_argument(
        "--func",
        choices=list(BENCHMARKS.keys()),
        default="rastrigin",
        help="Función objetivo continua.",
    )
    parser.add_argument(
        "--repr",
        choices=["binary", "real"],
        default="real",
        help="Representación para modo single.",
    )
    parser.add_argument(
        "--crossover",
        choices=["blx_alpha", "arithmetic"],
        default="blx_alpha",
        help="Cruce para representación real.",
    )
    parser.add_argument(
        "--selection",
        choices=["roulette", "tournament"],
        default="tournament",
        help="Operador de selección.",
    )
    parser.add_argument("--dims", type=int, help="Dimensiones (por defecto las del benchmark).")
    parser.add_argument("--pop-size", type=int, default=60, help="Tamaño de población.")
    parser.add_argument("--generations", type=int, default=80, help="Número de generaciones.")
    parser.add_argument("--n", type=int, default=8, help="Número de reinas (modo nreinas).")
    parser.add_argument(
        "--perm-crossover",
        choices=["ox", "pmx"],
        default="ox",
        help="Cruce de permutaciones para N-Reinas.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Semilla aleatoria.")
    parser.add_argument("--save", type=Path, help="Guardar figura PNG en lugar o además de mostrar.")
    parser.add_argument("--export-csv", type=Path, help="Exportar tabla de resumen a archivo CSV.")
    parser.add_argument("--no-show", action="store_true", help="No mostrar ventana gráfica.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)

    if args.mode == "nreinas":
        cfg = NQueensConfig(
            n=args.n,
            pop_size=max(args.pop_size, 100),
            generations=max(args.generations, 400),
            crossover=args.perm_crossover,
            seed=args.seed,
        )
        res = solve_n_queens(cfg)
        print(f"N={res.n} | Resuelto={res.solved} | Colisiones={res.collisions} | Gen={res.generations_used}")
        print(format_board_ascii(res.solution))
        if args.save is not None or not args.no_show:
            plot_n_queens_board(res, save_path=args.save, show=not args.no_show)
        return 0

    bench = get_benchmark(args.func)
    dims = args.dims if args.dims is not None else bench.default_dims

    if args.mode == "single":
        cfg = GAConfig(
            representation=args.repr,
            dims=dims,
            bounds=bench.bounds,
            pop_size=args.pop_size,
            generations=args.generations,
            selection="roulette" if args.repr == "binary" else args.selection,
            real_crossover=args.crossover,
            p_mutation=0.01 if args.repr == "binary" else 0.20,
            maximize=bench.maximize,
            seed=args.seed,
        )
        res = run_ga(bench, cfg)
        print(f"Benchmark: {bench.name} (dims={dims}) | Representación: {cfg.representation}")
        print(f"Mejor solución: {res.best_solution}")
        print(f"Mejor f(x): {res.best_fitness:.6f}")
        if res.best_chromosome_binary:
            print(f"Cromosoma binario: {res.best_chromosome_binary}")
        if args.save is not None or not args.no_show:
            plot_ga_results(res, bench, save_path=args.save, show=not args.no_show)
        return 0

    # Modo compare: Binario (Ruleta) vs Real (BLX-α) vs Real (Aritmético)
    configs = {
        "Binario (Ruleta, 1-pto)": GAConfig(
            representation="binary",
            dims=dims,
            bounds=bench.bounds,
            precision=0.001 if dims > 1 else 0.0001,
            pop_size=args.pop_size,
            generations=args.generations,
            selection="roulette",
            p_mutation=0.015,
            maximize=bench.maximize,
            seed=args.seed,
        ),
        "Real (BLX-α + Gaussiana)": GAConfig(
            representation="real",
            dims=dims,
            bounds=bench.bounds,
            pop_size=args.pop_size,
            generations=args.generations,
            selection="tournament",
            real_crossover="blx_alpha",
            blx_alpha=0.5,
            p_mutation=0.25,
            gaussian_sigma=0.08,
            maximize=bench.maximize,
            seed=args.seed,
        ),
        "Real (Aritmético + Gaussiana)": GAConfig(
            representation="real",
            dims=dims,
            bounds=bench.bounds,
            pop_size=args.pop_size,
            generations=args.generations,
            selection="tournament",
            real_crossover="arithmetic",
            p_mutation=0.25,
            gaussian_sigma=0.08,
            maximize=bench.maximize,
            seed=args.seed,
        ),
    }

    results = {label: run_ga(bench, cfg) for label, cfg in configs.items()}
    print(f"=== Comparación en {bench.name} (dims={dims}) ===")
    print(f"{'Configuración':<32} | {'Mejor f(x)':>12} | {'Media final':>12} | {'Diversidad':>10}")
    print("-" * 74)
    for label, res in results.items():
        last = res.history[-1]
        print(
            f"{label:<32} | {res.best_fitness:>12.6f} | {last.mean_fitness:>12.6f} | {last.diversity_phenotype:>10.4f}"
        )

    if args.export_csv is not None:
        args.export_csv.parent.mkdir(parents=True, exist_ok=True)
        with args.export_csv.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                ["configuracion", "benchmark", "dims", "mejor_fx", "media_final", "std_final", "diversidad_final"]
            )
            for label, res in results.items():
                last = res.history[-1]
                writer.writerow(
                    [
                        label,
                        bench.name,
                        dims,
                        f"{res.best_fitness:.8f}",
                        f"{last.mean_fitness:.8f}",
                        f"{last.std_fitness:.8f}",
                        f"{last.diversity_phenotype:.8f}",
                    ]
                )
        print(f"Resumen exportado a: {args.export_csv}")

    if args.save is not None or not args.no_show:
        plot_representation_comparison(results, bench, save_path=args.save, show=not args.no_show)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
