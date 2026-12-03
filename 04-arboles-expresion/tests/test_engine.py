import math

import numpy as np
import pytest

from expression_lab.engine import (
    ExpressionError, DomainPolicy, parse_expression, evaluate, evaluation_steps, traversal,
    variables, to_nary, tree_height, sample_curve,
)


@pytest.mark.parametrize("expression,expected", [
    ("(3+5)*2-4/2", 14), ("2+3*4", 14), ("2^3^2", 512),
    ("-2^2", -4), ("(-2)^2", 4), ("2^-2", .25), ("2**3", 8),
    ("8/4/2", 1), ("8-4-2", 2), ("2(3+4)", 14),
    ("(2+1)(4-1)", 9), ("2sin(pi/2)", 2), ("sen(π/2)", 1),
    ("sqrt(9)", 3), ("raiz(16)", 4), ("abs(-2)", 2),
    ("ln(e)", 1), ("log(e)", 1), ("log10(100)", 2),
    ("exp(0)", 1), ("1e-3 + .5", .501), ("2 × 3 − 1", 5),
    ("cos(0)", 1), ("atan(1)", math.pi / 4), ("asin(1)", math.pi / 2),
    ("acos(1)", 0), ("+2", 2), ("2--3", 5), ("0^0", 1),
])
def test_arithmetic(expression, expected):
    assert evaluate(parse_expression(expression), {}) == pytest.approx(expected)


@pytest.mark.parametrize("expression", [
    "", "2+", "(2+3", "2+3)", "sin x", "sin()", "x=2", "2,5",
    "__import__('os')", "x.__class__", "open(x)", "[1,2]", "1e999",
    "1..2", "2 3", "xy", "x;1", "1//2", "max(1)", "()", "*2",
])
def test_invalid_input(expression):
    with pytest.raises(ExpressionError): parse_expression(expression)


@pytest.mark.parametrize("expression", ["1/0", "sqrt(-1)", "ln(0)", "log(-1)", "asin(2)", "acos(-2)", "(-1)^0.5", "exp(999)", "tan(pi/2)", "0^-1"])
def test_domains(expression):
    with pytest.raises(ExpressionError): evaluate(parse_expression(expression), {})
    assert evaluation_steps(parse_expression(expression), {})[-1].error


def test_variables_and_implicit_multiplication():
    root = parse_expression("a*x^2 + 2x + b")
    assert variables(root) == ["a", "b", "x"]
    assert evaluate(root, {"a": 2, "b": -1, "x": 3}) == 23
    with pytest.raises(ExpressionError): evaluate(root, {"x": 2})


def test_binary_and_nary_preserve_meaning():
    binary = parse_expression("(x+2+3+4)*(2*3*4) - 8/2^2")
    nary = to_nary(binary)
    assert len(traversal(nary)) < len(traversal(binary))
    assert max(len(n.children) for n in traversal(binary)) <= 2
    assert max(len(n.children) for n in traversal(nary)) == 4
    for x in [-3, 0, 4]:
        assert evaluate(binary, {"x": x}) == pytest.approx(evaluate(nary, {"x": x}))


def test_non_associative_operations_stay_binary():
    nary = to_nary(parse_expression("20-5-2 + 16/4/2 + 2^3^2"))
    assert all(len(n.children) == 2 for n in traversal(nary) if n.value in ("-", "/", "^"))
    assert evaluate(nary, {}) == 527


def test_traversal_and_steps():
    root = parse_expression("(3+5)*2")
    assert [n.value for n in traversal(root, "postorder")] == ["3", "5", "+", "2", "*"]
    assert [n.value for n in traversal(root, "preorder")] == ["*", "+", "3", "5", "2"]
    assert [n.value for n in traversal(root, "inorder")] == ["3", "+", "5", "*", "2"]
    assert [n.value for n in traversal(root, "level")] == ["*", "+", "2", "3", "5"]
    steps = evaluation_steps(root, {})
    assert [s.result for s in steps] == [8, 16]
    assert steps[-1].node.id == root.id
    assert tree_height(root) == 3


def test_failed_subexpression_stops_resolution():
    steps = evaluation_steps(parse_expression("(1+2)/(3-3)+10"), {})
    assert len(steps) == 3
    assert steps[-1].error.startswith("División")
    assert [s.result for s in steps[:2]] == [3, 0]


def test_constant_and_parameter_curves():
    xs, ys = sample_curve(parse_expression("4"), "x", {}, -2, 2)
    assert np.all(ys == 4)
    xs, ys = sample_curve(parse_expression("a*x^2+b"), "x", {"a": 2, "b": 1}, -2, 2)
    assert np.allclose(ys, 2 * xs ** 2 + 1)


@pytest.mark.parametrize("expression", ["1/(x-0.133)", "tan(x)", "(x-0.133)^-1"])
def test_poles_are_not_joined(expression):
    _, ys = sample_curve(parse_expression(expression), "x", {}, -2, 2)
    assert np.isnan(ys).any()
    assert np.isfinite(ys).any()


def test_real_domain_plot():
    xs, ys = sample_curve(parse_expression("sqrt(x)"), "x", {}, -2, 2)
    assert np.isnan(ys[xs < 0]).all()
    assert np.isfinite(ys[xs >= 0]).all()
    _, invalid = sample_curve(parse_expression("sqrt(-1)"), "x", {}, -2, 2)
    assert np.isnan(invalid).all()
    with pytest.raises(ExpressionError): sample_curve(parse_expression("x"), "x", {}, 2, -2)


def test_complexity_limits():
    with pytest.raises(ExpressionError): parse_expression("(" * 42 + "1" + ")" * 42)
    with pytest.raises(ExpressionError): parse_expression("+".join(["1"] * 70))


def test_protected_square_root_is_explicit_and_consistent():
    policy = DomainPolicy(protected=True)
    root = parse_expression("sqrt(x-4)+1")
    assert evaluate(root, {"x": 0}, policy) == 3
    steps = evaluation_steps(root, {"x": 0}, policy)
    adjusted = [step for step in steps if step.adjustment]
    assert len(adjusted) == 1
    assert adjusted[0].substituted == "sqrt(abs(-4))"
    assert adjusted[0].result == 2
    assert steps[-1].result == 3
    xs, ys = sample_curve(root, "x", {}, -6, 6, policy=policy)
    assert np.allclose(ys, np.sqrt(np.abs(xs - 4)) + 1)
    assert not evaluation_steps(root, {"x": 8}, policy)[1].adjustment


@pytest.mark.parametrize("protected", [False, True])
def test_zero_division_stays_undefined_in_both_modes(protected):
    policy = DomainPolicy(protected=protected)
    root = parse_expression("1/(x-1)")
    with pytest.raises(ExpressionError, match="División"): evaluate(root, {"x": 1}, policy)
    assert evaluation_steps(root, {"x": 1}, policy)[-1].error
    _, ys = sample_curve(root, "x", {}, -2, 2, policy=policy)
    assert np.isnan(ys).any()


def test_protection_does_not_hide_logarithm_errors():
    with pytest.raises(ExpressionError): evaluate(parse_expression("ln(-2)"), {}, DomainPolicy(True))
