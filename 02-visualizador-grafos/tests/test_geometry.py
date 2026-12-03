import pytest

from graph_explorer.geometry import _cubic_axis_bounds, bounds, edge_points
from graph_explorer.model import Edge, Graph, Node


def test_cubic_bounds_find_extrema_inside_curve():
    assert _cubic_axis_bounds(0, 100, 100, 0) == pytest.approx((0, 75))
    assert _cubic_axis_bounds(0, -100, -100, 0) == pytest.approx((-75, 0))
    assert _cubic_axis_bounds(0, 10, 20, 30) == pytest.approx((0, 30))


@pytest.mark.parametrize("curve", [-500, 500])
def test_bounds_contain_full_curved_edge_and_arrow(curve):
    graph = Graph([Node("A", 0, 0), Node("B", 100, 0)],
                  [Edge("A", "B", 1, curve=curve)])
    left, top, right, bottom = bounds(graph)
    start, controls, end, _, arrow = edge_points(graph, graph.edges[0])
    for index in range(201):
        t = index / 200
        x, y = [(1-t)**3 * start[k] + 3 * (1-t)**2 * t * controls[0][k] +
                3 * (1-t) * t*t * controls[1][k] + t**3 * end[k] for k in (0, 1)]
        assert left <= x <= right
        assert top <= y <= bottom
    assert all(left <= x <= right and top <= y <= bottom for x, y in arrow)
    # Fijar el encuadre con los controles sobredimensionaría la curva.
    assert max(abs(top), abs(bottom)) < 500


def test_bounds_include_self_loop_and_long_weight_label():
    graph = Graph([Node("A", 0, 0)], [Edge("A", "A", 0.000000123456789012345)])
    left, top, right, bottom = bounds(graph)
    assert top < -100
    _, _, _, label, arrow = edge_points(graph, graph.edges[0])
    text = f"{graph.edges[0].weight:.15g}"
    half_width = (len(text) * 11 + 8) / 2
    assert left < label[0] - half_width
    assert right > label[0] + half_width
    assert all(left <= x <= right and top <= y <= bottom for x, y in arrow)


def test_empty_graph_keeps_reference_canvas():
    assert bounds(Graph([], [])) == (0, 0, 1600, 977)
