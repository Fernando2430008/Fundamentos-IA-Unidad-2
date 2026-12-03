import zipfile

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

from graph_explorer.algorithms import ALGORITHMS, execute
from graph_explorer.exporters import export_excel, export_pdf
from graph_explorer.model import Edge, Graph, Node


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_full_exports_can_be_reopened(algorithm, tmp_path):
    g = Graph([Node("inicio", 0, 0), Node("a", 100, 120), Node("fin", 300, 0)],
              [Edge("inicio", "a", -2, "e0"), Edge("a", "fin", 4, "e1"), Edge("inicio", "fin", 9, "e2")])
    run = execute(g, algorithm, "inicio", "fin")
    excel, pdf = tmp_path / "report.xlsx", tmp_path / "report.pdf"
    export_excel(run, excel)
    export_pdf(run, pdf)
    wb = load_workbook(excel)
    assert wb["Resultado"]["B7"].value == run.cost
    assert wb["Pasos"].max_row == len(run.steps) + 1
    assert wb["Grafo"]["H5"].value == -2
    assert wb["Grafo"]["I5"].value == run.graph.edges[0].weight
    assert len(wb["Resultado"]._images) == 1
    if algorithm == "Floyd-Warshall":
        assert "Matrices" in wb.sheetnames
        assert wb["Matrices"].max_row > len(g.nodes) * len(run.steps)
    else:
        assert "Vectores" in wb.sheetnames
    reader = PdfReader(pdf)
    assert len(reader.pages) > 1
    text = "\n".join(page.extract_text() for page in reader.pages)
    assert "Resultado" in text or "Matrices iniciales" in text
    assert "fin" in text
    assert "Graph Explorer" in text
    with zipfile.ZipFile(excel) as file:
        assert file.testzip() is None


def test_node_names_are_not_excel_formulas(tmp_path):
    g = Graph([Node("=1+1", 0, 0), Node("B", 100, 0)], [Edge("=1+1", "B", 3, "e")])
    path = tmp_path / "literal.xlsx"
    export_excel(execute(g, "Dijkstra", "=1+1", "B"), path)
    wb = load_workbook(path)
    assert wb["Grafo"]["A5"].data_type == "s"
    assert wb["Grafo"]["A5"].value == "=1+1"


@pytest.mark.parametrize("weight", [1.2345678912345e-9, .123456789012345])
def test_fractional_costs_remain_visible_and_precise_in_reports(weight, tmp_path):
    graph = Graph([Node("A", 0, 0), Node("B", 120, 0)], [Edge("A", "B", weight, "e")])
    run = execute(graph, "Dijkstra", "A", "B")
    excel, pdf = tmp_path / "decimales.xlsx", tmp_path / "decimales.pdf"
    export_excel(run, excel)
    export_pdf(run, pdf)
    cell = load_workbook(excel)["Resultado"]["B7"]
    assert cell.value == pytest.approx(weight, rel=1e-14)
    if weight < 1e-6:
        # El formato fijo anterior mostraba un costo pequeño como cero.
        assert "E" in cell.number_format
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert f"{weight:.15g}" in text


def test_large_graph_with_long_names_exports_complete_matrices(tmp_path):
    ids = [f"N{i:02d}_" + "W" * 20 for i in range(20)]
    graph = Graph([Node(name, (i % 5) * 130, (i // 5) * 150) for i, name in enumerate(ids)], [])
    run = execute(graph, "Floyd-Warshall", ids[0], ids[-1])
    path = tmp_path / "matrices.pdf"
    export_pdf(run, path)
    text = "\n".join(page.extract_text() for page in PdfReader(path).pages)
    assert ids[0] in text and ids[-1] in text
    assert "Matriz de recorridos R" in text
    assert "intermedio" in text


def test_excel_rejects_oversized_history_before_writing(tmp_path):
    run = execute(Graph([Node("A", 0, 0)], []), "Dijkstra", "A", "A")
    run.steps = [run.steps[0]] * 149_797
    path = tmp_path / "demasiados_pasos.xlsx"
    with pytest.raises(ValueError, match="límite de filas"):
        export_excel(run, path)
    assert not path.exists()


@pytest.mark.parametrize("mode,cost,effective", [("original", -2, -2), ("absolute", 2, 2)])
def test_bellman_report_records_selected_weight_mode(mode, cost, effective, tmp_path):
    graph = Graph([Node("A", 0, 0), Node("B", 120, 0)], [Edge("A", "B", -2, "e")])
    run = execute(graph, "Bellman-Ford", "A", "B", weight_mode=mode)
    excel, pdf = tmp_path / "modo.xlsx", tmp_path / "modo.pdf"
    export_excel(run, excel)
    export_pdf(run, pdf)
    workbook = load_workbook(excel)
    assert workbook["Resultado"]["B7"].value == cost
    assert workbook["Grafo"]["H5"].value == -2
    assert workbook["Grafo"]["I5"].value == effective
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert ("pesos originales" if mode == "original" else "valor absoluto") in text


def test_floyd_negative_cycle_exports_no_finite_route(tmp_path):
    graph = Graph([Node("A", 0, 0), Node("B", 120, 0)],
                  [Edge("A", "B", -2, "e1"), Edge("B", "A", 1, "e2")])
    run = execute(graph, "Floyd-Warshall", "A", "B", weight_mode="original")
    excel, pdf = tmp_path / "ciclo.xlsx", tmp_path / "ciclo.pdf"
    export_excel(run, excel)
    export_pdf(run, pdf)
    workbook = load_workbook(excel)
    assert workbook["Resultado"]["B7"].value == "−∞"
    assert any(cell.value == "−∞" for row in workbook["Matrices"].iter_rows() for cell in row)
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert "ciclo negativo" in text and "−∞" in text
