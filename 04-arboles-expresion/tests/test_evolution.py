"""Regresión real, restricciones genéticas y métricas de la referencia."""
import csv
import math
from dataclasses import replace

import numpy as np
import pytest

from expression_lab.csv_data import Dataset, BOARD_EXPRESSION, board_dataset, compare_dataset, write_dataset_csv, read_xy_csv
from expression_lab.engine import parse_expression, traversal, tree_height, ExpressionError
from expression_lab.evolution import EvolutionConfig, SymbolicRegressor, EvolutionCancelled, write_evolution_csv


def test_search_improves_fit_preserves_elites_and_is_reproducible(tmp_path):
    x = np.linspace(-2, 2, 41)
    data = Dataset.create(x, 2 * x + 1)
    config = EvolutionConfig(population=70, generations=16, operations=("+", "-", "*"), seed=42)
    history = []
    SymbolicRegressor(data, config).run(history.append)
    assert len(history) == 17
    assert history[-1].best.mse < history[0].best.mse
    assert history[-1].best.mse < 1e-8
    assert all(b.best.fitness <= a.best.fitness for a, b in zip(history, history[1:]))
    for generation in history:
        assert len(generation.population) == config.population
        assert generation.evaluated == config.population
        assert len({item.id for item in generation.population}) == config.population
        for item in generation.population:
            assert tree_height(item.root) <= config.max_height
            assert all(node.value in (*config.operations, "neg", "pos") for node in traversal(item.root) if node.children)
            assert len({node.id for node in traversal(item.root)}) == len(traversal(item.root))
    assert any(g.crossed for g in history) and any(g.mutated for g in history)
    again = []
    SymbolicRegressor(data, config).run(again.append)
    assert [(g.best.expression, g.best.fitness) for g in history] == [(g.best.expression, g.best.fitness) for g in again]
    path = tmp_path / "evolucion.csv"
    write_evolution_csv(path, history, config)
    with path.open(encoding="utf-8-sig") as stream: rows = list(csv.DictReader(stream))
    assert len(rows) == 17 and rows[-1]["formula_elite"] == history[-1].best.expression


def test_all_observations_are_used_and_invalid_candidate_is_penalized():
    data = Dataset.create([1, 2, 0], [1, .5, 10])
    engine = SymbolicRegressor(data, EvolutionConfig())
    bad = engine.evaluate(engine.individual(parse_expression("1/x"), "Prueba"))
    assert math.isinf(bad.fitness)
    constant = engine.evaluate(engine.individual(parse_expression("0"), "Prueba"))
    assert constant.mse == pytest.approx((1 + .25 + 100) / 3)


def test_cancellation_does_not_publish_partial_generation():
    history, checkpoints = [], []
    def checkpoint():
        checkpoints.append(1)
        if len(checkpoints) == 7: raise EvolutionCancelled()
    with pytest.raises(EvolutionCancelled):
        SymbolicRegressor(Dataset.create([0, 1], [0, 1]), EvolutionConfig(population=10)).run(history.append, checkpoint)
    assert not history


@pytest.mark.parametrize("change", [{"population": 2}, {"elites": 70}, {"tournament": 71}, {"max_height": 0},
                                   {"operations": ()}, {"operations": ("eval",)}, {"mutation": float("nan")}, {"metric": "r2"}])
def test_configuration_rejects_impossible_search(change):
    with pytest.raises(ExpressionError): replace(EvolutionConfig(), **change).validate()


def test_explicit_seed_and_height_one_and_undefined_nmse():
    data = Dataset.create([0, 1], [0, 0])
    with pytest.raises(ExpressionError, match="NMSE"):
        SymbolicRegressor(data, EvolutionConfig(metric="nmse"))
    with pytest.raises(ExpressionError):
        SymbolicRegressor(data, EvolutionConfig(operations=("+",)), parse_expression("sin(x)"))
    history = []
    SymbolicRegressor(data, EvolutionConfig(population=4, generations=2, max_height=1)).run(history.append)
    assert all(tree_height(item.root) == 1 for g in history for item in g.population)


def test_board_reference_has_both_endpoints_and_exact_metrics(tmp_path):
    data = board_dataset()
    assert data.x.size == 20001 and data.x[0] == -10 and data.x[-1] == 10
    assert np.allclose(np.diff(data.x), .001)
    score = compare_dataset(parse_expression(BOARD_EXPRESSION), data, {})
    assert score.mse == score.nmse == score.rmse == 0
    assert score.r2 == 1
    path = tmp_path / "pizarron.csv"
    write_dataset_csv(path, data)
    loaded = read_xy_csv(path)
    assert np.array_equal(loaded.x, data.x) and np.array_equal(loaded.y, data.y)
