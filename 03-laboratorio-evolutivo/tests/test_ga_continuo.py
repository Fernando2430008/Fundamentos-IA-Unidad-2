"""Pruebas para algoritmos genéticos binarios, reales, benchmarks y graficación."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from benchmarks import get_benchmark
from ga_continuo import (
    GAConfig,
    binary_hamming_diversity,
    compute_chromosome_bits,
    decode_binary_chromosome,
    plot_ga_results,
    plot_representation_comparison,
    run_ga,
)
from main import main as lab_main


def test_binary_decoding_matches_reference_formula():
    bits_len = compute_chromosome_bits(0.0, 1.0, 0.0001)
    assert bits_len == 14
    zeros = np.zeros(bits_len, dtype=np.int8)
    ones = np.ones(bits_len, dtype=np.int8)
    assert decode_binary_chromosome(zeros, 1, bits_len, (0.0, 1.0))[0] == 0.0
    assert abs(decode_binary_chromosome(ones, 1, bits_len, (0.0, 1.0))[0] - 1.0) < 1e-12


def test_binary_ga_optimizes_multimodal_base_function():
    bench = get_benchmark("multimodal_base")
    cfg = GAConfig(
        representation="binary",
        dims=1,
        bounds=bench.bounds,
        precision=0.0001,
        pop_size=50,
        generations=50,
        selection="roulette",
        p_crossover=0.85,
        p_mutation=0.01,
        maximize=True,
        seed=7,
    )
    res = run_ga(bench, cfg)
    assert res.best_chromosome_binary is not None
    assert len(res.history) == 50
    # El máximo global de la función multimodal base supera 0.99 cerca de x = 0.1
    assert res.best_fitness >= 0.98
    assert res.best_fitness >= res.history[0].best_fitness
    assert all(h.diversity_genotypic is not None for h in res.history)


def test_real_ga_blx_and_arithmetic_minimize_sphere_and_rastrigin():
    sphere = get_benchmark("sphere")
    for crossover in ("blx_alpha", "arithmetic"):
        cfg = GAConfig(
            representation="real",
            dims=4,
            bounds=sphere.bounds,
            pop_size=60,
            generations=80,
            selection="tournament",
            real_crossover=crossover,
            p_mutation=0.25,
            gaussian_sigma=0.06,
            maximize=False,
            seed=11,
        )
        res = run_ga(sphere, cfg)
        assert res.best_chromosome_binary is None
        assert res.best_fitness < 0.05
        assert res.best_fitness <= res.history[0].best_fitness
        assert np.all(res.final_population_real >= sphere.bounds[0])
        assert np.all(res.final_population_real <= sphere.bounds[1])

    rastrigin = get_benchmark("rastrigin")
    cfg_r = GAConfig(
        representation="real",
        dims=3,
        bounds=rastrigin.bounds,
        pop_size=80,
        generations=100,
        selection="tournament",
        real_crossover="blx_alpha",
        p_mutation=0.25,
        gaussian_sigma=0.08,
        maximize=False,
        seed=21,
    )
    res_r = run_ga(rastrigin, cfg_r)
    assert res_r.best_fitness < 2.0


def test_diversity_and_plotting_export_png(tmp_path):
    pop_uniform = np.zeros((10, 8), dtype=np.int8)
    assert binary_hamming_diversity(pop_uniform) == 0.0

    bench = get_benchmark("multimodal_base")
    res_bin = run_ga(
        bench,
        GAConfig(
            representation="binary",
            dims=1,
            bounds=bench.bounds,
            pop_size=30,
            generations=20,
            maximize=True,
            seed=1,
        ),
    )
    res_real = run_ga(
        bench,
        GAConfig(
            representation="real",
            dims=1,
            bounds=bench.bounds,
            pop_size=30,
            generations=20,
            selection="tournament",
            maximize=True,
            seed=1,
        ),
    )

    single_png = tmp_path / "single.png"
    cmp_png = tmp_path / "compare.png"
    fig1 = plot_ga_results(res_bin, bench, save_path=single_png, show=False)
    fig2 = plot_representation_comparison(
        {"Binario": res_bin, "Real": res_real}, bench, save_path=cmp_png, show=False
    )
    plt.close(fig1)
    plt.close(fig2)
    assert single_png.exists() and single_png.stat().st_size > 1000
    assert cmp_png.exists() and cmp_png.stat().st_size > 1000


def test_cli_compare_runs_cleanly(tmp_path, capsys):
    out_png = tmp_path / "cli_cmp.png"
    out_csv = tmp_path / "cli_cmp.csv"
    rc = lab_main(
        [
            "--mode",
            "compare",
            "--func",
            "sphere",
            "--dims",
            "3",
            "--generations",
            "25",
            "--save",
            str(out_png),
            "--export-csv",
            str(out_csv),
            "--no-show",
        ]
    )
    assert rc == 0
    assert out_png.exists()
    assert out_csv.exists()
    out = capsys.readouterr().out
    assert "Comparación" in out
