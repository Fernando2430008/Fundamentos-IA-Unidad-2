import random

import numpy as np
import pytest

from expression_lab.engine import (
    DomainPolicy, ExpressionError, evaluate, parse_expression, sample_curve,
    sampling_grid, traversal, tree_height, MAX_PLOT_SAMPLES,
)
from expression_lab.operations import OPERATIONS, generate_expression


@pytest.mark.parametrize("source,result", [
    ("7 % 3", 1), ("-7 % 3", 2), ("7 % -3", -2),
    ("2 + 7 % 3 * 4", 6), ("20 % 6 % 3", 2), ("2^3 % 3", 2),
])
def test_modulo(source, result):
    assert evaluate(parse_expression(source), {}) == result


def test_zero_modulo_has_specific_error():
    with pytest.raises(ExpressionError, match="módulo"):
        evaluate(parse_expression("4 % 0"), {})


def test_plot_step_endpoints_and_sampling():
    xs = sampling_grid(0, 1, step=0.3)
    assert np.allclose(xs, [0, 0.3, 0.6, 0.9, 1])
    assert np.allclose(sampling_grid(-1, 1, step=0.5), [-1, -.5, 0, .5, 1])
    assert np.array_equal(sampling_grid(0, 1, step=4), [0, 1])
    assert len(sampling_grid(0, 2, step=0.0001)) == MAX_PLOT_SAMPLES
    xs, ys = sample_curve(parse_expression("x^2"), "x", {}, -1, 1, step=.5)
    assert np.allclose(ys, xs ** 2)
    _, ys = sample_curve(parse_expression("x % 3"), "x", {}, -4, 4, step=.1)
    assert np.isnan(ys).any() and np.isfinite(ys).any()


@pytest.mark.parametrize("step", [0, -1, float("nan"), float("inf"), 0.0000001])
def test_plot_step_rejects_invalid_or_excessive_values(step):
    with pytest.raises(ExpressionError): sampling_grid(-6, 6, step=step)


def test_binary_height_limit_cannot_be_bypassed_by_associative_tree():
    assert tree_height(parse_expression("x+2", max_height=2)) == 2
    with pytest.raises(ExpressionError, match="3 niveles"):
        parse_expression("x+2+3", max_height=2)
    assert tree_height(parse_expression("sqrt(x)", max_height=2)) == 2
    with pytest.raises(ExpressionError): parse_expression("-x", max_height=1)


@pytest.mark.parametrize("height", [1, 2, 4, 8, 15])
def test_random_generation_respects_whitelist_height_and_real_values(height):
    pools = [["+"], ["%", "sqrt"], ["sin", "cos", "tan"], [op.key for op in OPERATIONS]]
    for seed in range(12):
        for selected in pools:
            source = generate_expression(selected, height, {"x": -3}, DomainPolicy(True), random.Random(seed))
            root = parse_expression(source, max_height=height)
            assert tree_height(root) <= height
            assert all(node.value in selected for node in traversal(root) if node.children)
            assert np.isfinite(evaluate(root, {"x": -3}, DomainPolicy(True)))
            assert len(source) <= 600
            assert len(traversal(root)) <= 120


def test_each_operation_can_generate_even_when_x_is_outside_its_domain():
    for operation in OPERATIONS:
        source = generate_expression([operation.key], 4, {"x": -10}, rng=random.Random(21))
        root = parse_expression(source)
        assert any(node.value == operation.key for node in traversal(root))
        assert np.isfinite(evaluate(root, {"x": -10}))


def test_generator_is_random_and_seed_reproducible():
    selected = ["+", "*", "sin"]
    first = generate_expression(selected, 6, rng=random.Random(41))
    assert first == generate_expression(selected, 6, rng=random.Random(41))
    assert len({generate_expression(selected, 6, rng=random.Random(seed)) for seed in range(10)}) > 1
    assert len({generate_expression(selected, 1, rng=random.Random(seed)) for seed in range(10)}) > 1


@pytest.mark.parametrize("selected,height", [([], 4), (["unknown"], 4), (["+"], 0), (["+"], 16), (["+"], True)])
def test_generator_validation(selected, height):
    with pytest.raises(ExpressionError): generate_expression(selected, height)
