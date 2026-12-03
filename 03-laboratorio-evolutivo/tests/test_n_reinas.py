"""Pruebas unitarias para el módulo independiente n_reinas_ga.py."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from n_reinas_ga import (
    NQueensConfig,
    count_diagonal_collisions,
    format_board_ascii,
    is_valid_permutation,
    main as nqueens_main,
    order_crossover,
    plot_n_queens_board,
    pmx_crossover,
    solve_n_queens,
    swap_mutation,
)


def _brute_force_collisions(perm: list[int]) -> int:
    n = len(perm)
    return sum(
        1
        for i in range(n)
        for j in range(i + 1, n)
        if abs(i - j) == abs(perm[i] - perm[j])
    )


def test_diagonal_collisions_matches_bruteforce_and_known_solutions():
    known_8 = [0, 4, 7, 5, 2, 6, 1, 3]
    assert count_diagonal_collisions(known_8) == 0

    rng = np.random.default_rng(99)
    for _ in range(30):
        perm = rng.permutation(10).tolist()
        assert count_diagonal_collisions(perm) == _brute_force_collisions(perm)


def test_ox_pmx_and_swap_preserve_valid_permutations():
    rng = np.random.default_rng(123)
    for n in (6, 8, 12):
        p1 = rng.permutation(n).tolist()
        p2 = rng.permutation(n).tolist()
        c1_ox, c2_ox = order_crossover(p1, p2, rng)
        c1_pmx, c2_pmx = pmx_crossover(p1, p2, rng)
        m = swap_mutation(p1, rng)
        for child in (c1_ox, c2_ox, c1_pmx, c2_pmx, m):
            assert is_valid_permutation(child, n)


def test_solve_n_queens_8_and_12_find_zero_collision_solution():
    res8 = solve_n_queens(
        NQueensConfig(n=8, pop_size=100, generations=400, crossover="ox", seed=42)
    )
    assert res8.solved
    assert res8.collisions == 0
    assert is_valid_permutation(res8.solution, 8)
    assert count_diagonal_collisions(res8.solution) == 0

    res12 = solve_n_queens(
        NQueensConfig(n=12, pop_size=140, generations=600, crossover="pmx", seed=42)
    )
    assert res12.solved
    assert res12.collisions == 0
    assert is_valid_permutation(res12.solution, 12)
    assert count_diagonal_collisions(res12.solution) == 0


def test_ascii_and_plot_board(tmp_path):
    res = solve_n_queens(NQueensConfig(n=8, pop_size=100, generations=300, seed=5))
    ascii_board = format_board_ascii(res.solution)
    lines = ascii_board.splitlines()
    assert len(lines) == 8
    assert all(line.split().count("Q") == 1 for line in lines)

    img = tmp_path / "tablero_8.png"
    fig = plot_n_queens_board(res, save_path=img, show=False)
    plt.close(fig)
    assert img.exists() and img.stat().st_size > 1000


def test_nqueens_cli(tmp_path, capsys):
    img = tmp_path / "n12.png"
    rc = nqueens_main(["--n", "8", "--crossover", "pmx", "--seed", "7", "--save", str(img), "--no-show"])
    assert rc == 0
    assert img.exists()
    out = capsys.readouterr().out
    assert "Colisiones: 0" in out
