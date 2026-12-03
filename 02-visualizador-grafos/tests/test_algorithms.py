import json
import math
import random

import networkx as nx
import pytest

from graph_explorer.algorithms import ALGORITHMS, execute, number, weight_mode_for
from graph_explorer.model import Edge, Graph, Node, default_graph


def graph(ids, edges):
    return Graph([Node(n, i * 100, (i % 3) * 130) for i, n in enumerate(ids)],
                 [Edge(u, v, w, f"test{i}") for i, (u, v, w) in enumerate(edges)])


def oracle(g, positive=False):
    result = nx.MultiDiGraph()
    result.add_nodes_from(g.ids)
    for e in g.edges:
        result.add_edge(e.source, e.target, weight=abs(e.weight) if positive else e.weight)
    return result


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_default_against_independent_algorithm(algorithm):
    g = default_graph()
    expected = oracle(g, positive=algorithm != "Bellman-Ford")
    for start, target in [("29", "70"), ("6", "25"), ("666", "13"), ("44", "11"), ("70", "29"), ("12", "16")]:
        run = execute(g, algorithm, start, target)
        distances = nx.single_source_bellman_ford_path_length(expected, start)
        assert run.cost == distances.get(target, math.inf)
        if run.path:
            assert run.path[0] == start and run.path[-1] == target
            edges = {e.id: e for e in run.graph.edges}
            assert sum(edges[e].weight for e in run.path_edges) == run.cost
            assert [(edges[e].source, edges[e].target) for e in run.path_edges] == list(zip(run.path, run.path[1:]))
        assert run.steps[-1].kind == "result"
        assert run.steps[0].distances[start] == 0
        assert [e.weight for e in g.edges] == [e.weight for e in default_graph().edges]


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_random_graphs_and_zero_weights(algorithm):
    rng = random.Random(84)
    for trial in range(8):
        ids = list("ABCDEFG")
        edges = [(a, b, rng.randrange(0, 16)) for a in ids for b in ids if a != b and rng.random() < .3]
        g = graph(ids, edges)
        expected = oracle(g)
        for source, target in [("A", "G"), ("B", "D"), ("C", "C")]:
            run = execute(g, algorithm, source, target)
            distance = nx.single_source_dijkstra_path_length(expected, source).get(target, math.inf)
            assert run.cost == distance
            if algorithm == "A*":
                for edge in g.edges:
                    assert run.heuristic[edge.source] <= edge.weight + run.heuristic[edge.target] + 1e-8


def test_bellman_pdf_reference():
    # Grafo del PDF adjunto: el resultado desde z es u=2,v=4,x=7,y=-2,z=0.
    g = graph(list("uvxyz"), [("u", "v", 5), ("u", "x", 8), ("u", "y", -4), ("v", "u", -2),
                              ("x", "v", -3), ("x", "y", 9), ("y", "v", 7), ("y", "z", 2),
                              ("z", "u", 6), ("z", "x", 7)])
    run = execute(g, "Bellman-Ford", "z", "y")
    assert run.distances == {"u": 2, "v": 4, "x": 7, "y": -2, "z": 0}
    assert run.path == ["z", "x", "v", "u", "y"]
    assert any(s.kind == "check" for s in run.steps)
    assert any(s.accepted is False for s in run.steps)
    assert any(s.accepted is True for s in run.steps)


def test_negative_cycles_are_propagated_only_where_reachable():
    g = graph(list("sabtxy"), [("s", "a", 1), ("a", "b", -4), ("b", "a", 1),
                               ("b", "t", 2), ("s", "x", 7), ("y", "y", -1)])
    bad = execute(g, "Bellman-Ford", "s", "t")
    assert bad.status == "negative_cycle" and bad.cost == -math.inf and not bad.path
    good = execute(g, "Bellman-Ford", "s", "x")
    assert good.status == "ok" and good.cost == 7
    assert good.distances["y"] == math.inf
    assert good.distances["a"] == -math.inf


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_parallel_edges_self_loops_and_start_equals_end(algorithm):
    g = graph(["s", "a", "t"], [("s", "a", 20), ("s", "a", 2), ("a", "s", 3),
                                ("a", "a", 0), ("a", "t", 4)])
    run = execute(g, algorithm, "s", "t")
    assert run.cost == 6 and run.path_edges[0] == "test1"
    same = execute(g, algorithm, "s", "s")
    assert same.cost == 0 and same.path == ["s"]


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_disconnected_nodes(algorithm):
    run = execute(graph(["a", "b"], []), algorithm, "a", "b")
    assert run.status == "unreachable" and run.cost == math.inf and not run.path


def test_floyd_reference_and_full_matrix_trace():
    edges = [("A", "B", 6), ("A", "D", 5), ("A", "G", 8), ("B", "C", 7), ("B", "D", 1),
             ("C", "D", 4), ("C", "E", 11), ("C", "F", 2), ("D", "E", 6), ("D", "H", 3),
             ("E", "F", 2), ("E", "G", 10), ("F", "H", 4), ("G", "H", 2)]
    g = graph(list("ABCDEFGH"), edges + [(b, a, w) for a, b, w in edges])
    run = execute(g, "Floyd-Warshall", "A", "H")
    assert run.cost == 8
    assert run.steps[1].matrix[1][6] == 14  # B->G pasando por A, como la imagen.
    assert run.steps[1].matrix[3][6] == 13
    expected = dict(nx.all_pairs_dijkstra_path_length(oracle(g)))
    for i, a in enumerate(g.ids):
        for j, b in enumerate(g.ids):
            assert run.steps[-1].matrix[i][j] == expected[a][b]
    assert len(run.steps) == len(g.nodes) + 2
    assert run.steps[0].matrix[1][6] == math.inf


def test_model_save_load_rename_and_remove(tmp_path):
    g = default_graph()
    g.rename("29", "origen")
    g.nodes[0].x = 820
    g.edges[0].weight = 1.5
    path = tmp_path / "grafo.json"
    g.save(path)
    loaded = Graph.load(path)
    assert loaded == g
    assert loaded.edges[0].source == "origen"
    loaded.remove_node("origen")
    assert "origen" not in loaded.ids
    assert all("origen" not in (e.source, e.target) for e in loaded.edges)
    with pytest.raises(ValueError):
        loaded.rename("7", "21")
    with pytest.raises(ValueError):
        graph(["x", "x"], []).validate()


def test_negative_weight_policy_and_validation():
    g = graph(["a", "b"], [("a", "b", -5)])
    assert execute(g, "Bellman-Ford", "a", "b").cost == -5
    for name in ("Dijkstra", "A*", "Floyd-Warshall"):
        run = execute(g, name, "a", "b")
        assert run.cost == 5 and run.converted == 1
        assert run.original_graph.edges[0].weight == -5
    assert g.edges[0].weight == -5
    with pytest.raises(ValueError):
        execute(g, "Dijkstra", "missing", "b")


def test_default_negative_weights_match_the_reference_image():
    expected = {("11", "21"): -2, ("11", "24"): -7, ("6", "9"): -7, ("9", "10"): -3,
                ("5", "20"): -2, ("3", "69"): -6, ("23", "16"): -11, ("666", "13"): -777}
    g = default_graph()
    assert {(e.source, e.target): e.weight for e in g.edges if e.weight < 0} == expected
    assert execute(g, "Bellman-Ford", "6", "9").cost == -7
    assert execute(g, "Bellman-Ford", "6", "9", weight_mode="absolute").cost == 7
    assert execute(g, "Bellman-Ford", "666", "13").cost == -777
    assert execute(g, "Bellman-Ford", "666", "13", weight_mode="absolute").cost == 777
    assert {(e.source, e.target): e.weight for e in g.edges if e.weight < 0} == expected


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_absolute_mode_is_explicit_and_preserves_original_graph(algorithm):
    g = graph(["a", "b"], [("a", "b", -5)])
    run = execute(g, algorithm, "a", "b", weight_mode="absolute")
    assert run.cost == 5 and run.converted == 1 and run.weight_mode == "absolute"
    assert run.graph.edges[0].weight == 5
    assert run.original_graph.edges[0].weight == -5 and g.edges[0].weight == -5
    assert "valor absoluto" in run.note


@pytest.mark.parametrize("algorithm", ("Dijkstra", "A*"))
def test_original_mode_rejects_negative_weights_with_a_clear_notice(algorithm):
    g = graph(["s", "t", "other"], [("s", "t", 4), ("other", "other", -1)])
    # El aviso también aplica a negativos fuera del recorrido elegido.
    with pytest.raises(ValueError, match=rf"{algorithm.replace('*', r'\*')} no admite pesos negativos"):
        execute(g, algorithm, "s", "t", weight_mode="original")
    run = execute(graph(["s", "t"], [("s", "t", 4)]), algorithm, "s", "t", weight_mode="original")
    assert run.cost == 4 and run.weight_mode == "original"


@pytest.mark.parametrize("mode", ("unknown", None, True, 0))
def test_invalid_weight_modes_are_rejected(mode):
    g = graph(["a"], [])
    with pytest.raises(ValueError, match="Modo de pesos"):
        execute(g, "Bellman-Ford", "a", "a", weight_mode=mode)
    with pytest.raises(ValueError, match="Modo de pesos"):
        weight_mode_for("Bellman-Ford", mode)


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_weight_mode_helper_resolves_auto_and_explicit_choices(algorithm):
    assert weight_mode_for(algorithm) == ("original" if algorithm == "Bellman-Ford" else "absolute")
    for mode in ("original", "absolute"):
        assert weight_mode_for(algorithm, mode) == mode
    with pytest.raises(ValueError, match="Algoritmo"):
        weight_mode_for("unknown")


def test_floyd_original_negative_edges_and_parallel_path_reconstruction():
    g = graph(["s", "a", "t"], [("s", "a", 8), ("s", "a", 2), ("s", "t", 12), ("a", "t", -5)])
    run = execute(g, "Floyd-Warshall", "s", "t", weight_mode="original")
    assert run.status == "ok" and run.cost == -3
    assert run.path == ["s", "a", "t"] and run.path_edges == ["test1", "test3"]
    assert run.converted == 0 and run.weight_mode == "original"
    assert "pesos originales" in run.note
    expected = nx.floyd_warshall(oracle(g))
    for i, a in enumerate(g.ids):
        for j, b in enumerate(g.ids):
            assert run.steps[-1].matrix[i][j] == expected[a][b]
    same = execute(g, "Floyd-Warshall", "a", "a", weight_mode="original")
    assert same.cost == 0 and same.path == ["a"] and not same.path_edges


def test_floyd_original_negative_cycles_affect_only_reachable_pairs():
    g = graph(list("sabtxy"), [("s", "a", 1), ("a", "b", -4), ("b", "a", 1),
                               ("b", "t", 2), ("s", "x", 7), ("y", "y", -1)])
    bad = execute(g, "Floyd-Warshall", "s", "t", weight_mode="original")
    assert bad.status == "negative_cycle" and bad.cost == -math.inf
    assert not bad.path and not bad.path_edges
    assert bad.distances == {"s": 0, "a": -math.inf, "b": -math.inf, "t": -math.inf, "x": 7, "y": math.inf}
    matrix, routes = bad.steps[-1].matrix, bad.steps[-1].routes
    for i, a in enumerate(g.ids):
        for j, b in enumerate(g.ids):
            affected = (a in "sab" and b in "abt") or a == b == "y"
            assert (matrix[i][j] == -math.inf) == affected
            if affected:
                assert routes[i][j] is None
    check = next(s for s in bad.steps if s.kind == "check")
    assert check.matrix == matrix and check.distances == bad.distances
    assert check.updated == ("a", "b", "t")
    assert any(c[3] == -math.inf and c[4] is None for c in check.changes)
    good = execute(g, "Floyd-Warshall", "s", "x", weight_mode="original")
    assert good.status == "ok" and good.path == ["s", "x"] and good.cost == 7
    same = execute(g, "Floyd-Warshall", "s", "s", weight_mode="original")
    assert same.status == "ok" and same.path == ["s"] and same.cost == 0
    same_cycle = execute(g, "Floyd-Warshall", "a", "a", weight_mode="original")
    assert same_cycle.status == "negative_cycle" and same_cycle.cost == -math.inf
    unreachable = execute(g, "Floyd-Warshall", "s", "y", weight_mode="original")
    assert unreachable.status == "unreachable" and unreachable.cost == math.inf


def test_floyd_original_negative_dags_match_an_independent_oracle():
    rng = random.Random(134)
    ids = list("ABCDEFG")
    for _ in range(8):
        g = graph(ids, [(a, b, rng.randrange(-8, 13)) for i, a in enumerate(ids) for b in ids[i + 1:]
                        if rng.random() < .6])
        expected = dict(nx.all_pairs_bellman_ford_path_length(oracle(g)))
        for source in ids:
            run = execute(g, "Floyd-Warshall", source, "G", weight_mode="original")
            assert run.distances == {node: expected[source].get(node, math.inf) for node in ids}
            if run.path:
                edges = {e.id: e for e in run.graph.edges}
                assert sum(edges[e].weight for e in run.path_edges) == run.cost


@pytest.mark.parametrize("data", [None, [], 7, {"version": 1, "nodes": {}, "edges": []},
                                  {"version": 1, "nodes": [None], "edges": []},
                                  {"version": True, "nodes": [], "edges": []}])
def test_malformed_graph_files_raise_user_facing_value_error(tmp_path, data):
    path = tmp_path / "malformed.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        Graph.load(path)


@pytest.mark.parametrize("bad_id", [None, True, "a\nline", "a\x00", "\ud800"])
def test_loading_does_not_coerce_invalid_node_ids(tmp_path, bad_id):
    data = {"version": 1, "nodes": [{"id": bad_id, "x": 0, "y": 0}], "edges": []}
    path = tmp_path / "invalid_id.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        Graph.load(path)


@pytest.mark.parametrize("bad_value", [True, "12", None, math.inf, 1e308])
def test_invalid_coordinate_values_cannot_enter_algorithms(tmp_path, bad_value):
    data = {"version": 1, "nodes": [{"id": "a", "x": bad_value, "y": 0}], "edges": []}
    path = tmp_path / "invalid_coordinate.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        Graph.load(path)
    with pytest.raises(ValueError):
        execute(Graph([Node("a", bad_value, 0)], []), "A*", "a", "a")


def test_invalid_edge_ids_and_renames_fail_without_mutating_graph():
    g = graph(["a", "b"], [("a", "b", 1)])
    for bad_id in (None, [], "", "illegal\x00"):
        g.edges[0].id = bad_id
        with pytest.raises(ValueError):
            g.validate()
    g.edges[0].id = "e"
    for old, new in (("missing", "c"), ("a", "a\x00"), ("a", None)):
        with pytest.raises(ValueError):
            g.rename(old, new)
        assert g.ids == ["a", "b"]
        assert g.edges[0].source == "a"


def test_number_preserves_weight_precision_in_comparisons():
    assert number(1_000_001) == "1000001"
    assert number(1_000_000.125) == "1000000.125"
    assert number(0.0000001) == "1e-07"
    assert number(-0.0) == "0"
    run = execute(graph(["a", "b"], [("a", "b", 1_000_000.125)]), "Bellman-Ford", "a", "b")
    assert "1000000.125" in run.steps[1].comparison
    assert "1000000.125" in run.summary
