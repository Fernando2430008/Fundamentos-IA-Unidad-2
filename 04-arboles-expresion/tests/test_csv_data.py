import csv
import json
import math

import numpy as np
import pytest

from expression_lab.csv_data import Dataset, FormulaRecord, read_xy_csv, compare_dataset, write_formulas_csv, write_comparison_csv, formula_dataset
from expression_lab.engine import DomainPolicy, ExpressionError, parse_expression


@pytest.mark.parametrize("text,x,y", [
    ("x,y\n0,1\n1,3\n", [0, 1], [1, 3]),
    ("0,1\n1,3\n", [0, 1], [1, 3]),
    ("X;Y\n1,5;2,25\n2;4\n", [1.5, 2], [2.25, 4]),
    ("x\ty\n0\t1\n\n1\t3\n", [0, 1], [1, 3]),
    ("x,y,extra\n0,1,algo\n1,3,otro\n", [0, 1], [1, 3]),
])
def test_csv_formats(tmp_path, text, x, y):
    path = tmp_path / "datos.csv"
    path.write_text(text, encoding="utf-8-sig")
    data = read_xy_csv(path)
    assert np.allclose(data.x, x)
    assert np.allclose(data.y, y)
    assert not data.x.flags.writeable


@pytest.mark.parametrize("text", ["", "x,y\n", "x\n1\n", "x,y\n1,\n", "x,y\n1,no\n", "x,y\n1,nan\n", "x,y\ninf,1\n", "foo,bar\n1,2\n"])
def test_csv_rejects_invalid_rows_instead_of_skipping_them(tmp_path, text):
    path = tmp_path / "mal.csv"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ExpressionError): read_xy_csv(path)


def test_metrics_known_values_and_parameters():
    data = Dataset.create([0, 1, 2], [0, 2, 4])
    score = compare_dataset(parse_expression("x"), data, {})
    assert score.mse == pytest.approx(5 / 3)
    assert score.nmse == pytest.approx(1 / 4)
    assert score.r2 == pytest.approx(3 / 8)
    legacy = compare_dataset(parse_expression("x"), data, {}, normalization="variance")
    assert legacy.nmse == pytest.approx(5 / 8)
    assert score.rmse == pytest.approx(math.sqrt(5 / 3))
    exact = compare_dataset(parse_expression("a*x"), data, {"a": 2})
    assert exact.mse == exact.nmse == exact.rmse == 0


def test_constant_y_and_domain_validation():
    score = compare_dataset(parse_expression("3"), Dataset.create([0, 1], [3, 3]), {})
    assert score.mse == score.rmse == 0
    assert score.nmse == 0 and score.r2 is None
    zero = compare_dataset(parse_expression("0"), Dataset.create([0, 1], [0, 0]), {})
    assert zero.nmse is None and zero.r2 is None
    data = Dataset.create([-1, 0, 1], [1, 0, 1])
    with pytest.raises(ExpressionError, match="1 de 3"):
        compare_dataset(parse_expression("sqrt(x)"), data, {})
    score = compare_dataset(parse_expression("sqrt(x)"), data, {}, policy=DomainPolicy(True))
    assert score.mse == 0
    with pytest.raises(ExpressionError): compare_dataset(parse_expression("1/x"), data, {})


def test_formula_export_preserves_context_and_reports_bad_domain(tmp_path):
    data = Dataset.create([0, 1, 2], [0, 2, 4])
    records = [FormulaRecord("f1", "a*x", {"a": 2, "x": 3}),
               FormulaRecord("f2", "x", {"x": 3}),
               FormulaRecord("f3", "ln(x)", {"x": 3}, protected=False)]
    path = tmp_path / "formulas.csv"
    write_formulas_csv(path, records, data)
    with path.open(encoding="utf-8-sig", newline="") as stream: rows = list(csv.DictReader(stream))
    assert len(rows) == 3
    assert rows[0]["formula"] == "a*x"
    assert json.loads(rows[0]["parametros"])["a"] == 2
    assert float(rows[0]["mse"]) == 0
    assert float(rows[1]["nmse"]) == pytest.approx(1 / 4)
    assert rows[1]["normalizacion_nmse"] == "energy"
    assert float(rows[1]["r2"]) == pytest.approx(3 / 8)
    assert rows[2]["mse"] == "" and "1 de 3" in rows[2]["estado"]
    write_formulas_csv(path, records)
    with path.open(encoding="utf-8-sig", newline="") as stream: rows = list(csv.DictReader(stream))
    assert rows[0]["estado"] == "Sin datos CSV"


def test_pointwise_export_preserves_every_observation_and_formula(tmp_path):
    data = Dataset.create([0, 1], [1, 1])
    path = tmp_path / "comparacion.csv"
    write_comparison_csv(path, FormulaRecord("f1", "1/x", {"x": 1}), data)
    with path.open(encoding="utf-8-sig", newline="") as stream: rows = list(csv.DictReader(stream))
    assert len(rows) == 2
    assert rows[0]["prediccion"] == "" and "dominio" in rows[0]["estado"]
    assert rows[1]["error"] == "0"
    assert all(row["formula"] == "1/x" for row in rows)
    loaded = read_xy_csv(path)
    assert np.array_equal(data.x, loaded.x) and np.array_equal(data.y, loaded.y)


@pytest.mark.parametrize("record", [{}, {"expression": "x", "environment": {}}, {"expression": "x", "environment": {"x": 1}, "variable": "z"}])
def test_formula_records_validate_context(record):
    with pytest.raises(ExpressionError): FormulaRecord.from_dict(record)


def test_formula_builds_exact_observations_including_both_endpoints():
    data = formula_dataset("y = x^2+1", -1, 1, .6)
    assert np.allclose(data.x, [-1, -.4, .2, .8, 1])
    assert np.array_equal(data.y, data.x**2 + 1)
    assert not data.x.flags.writeable and not data.y.flags.writeable
    constant = formula_dataset("f(x) = 3", 0, 1, .5)
    assert np.array_equal(constant.y, [3, 3, 3])
    dense = formula_dataset("x", 0, .099999, .000001)
    assert dense.x.size == 100000


@pytest.mark.parametrize("source,lo,hi,step", [("1/x", -1, 1, 1), ("sqrt(x)", -1, 1, 1),
                                               ("ln(x)", 0, 1, .5), ("a*x", 0, 1, .5),
                                               ("x", 1, 0, .1), ("x", 0, 1, 0), ("x", 0, 1, .000001)])
def test_formula_points_reject_invalid_domain_or_grid_without_filtering(source, lo, hi, step):
    with pytest.raises(ExpressionError): formula_dataset(source, lo, hi, step)


def test_formula_points_use_explicit_root_policy_and_equal_csv_observations(tmp_path):
    from expression_lab.csv_data import write_dataset_csv
    from expression_lab.evolution import EvolutionConfig, SymbolicRegressor
    data = formula_dataset("sqrt(x)", -2, 2, .5, DomainPolicy(True))
    assert np.array_equal(data.y, np.sqrt(np.abs(data.x)))
    path = tmp_path / "objetivo.csv"
    write_dataset_csv(path, data)
    imported = read_xy_csv(path)
    config = EvolutionConfig(population=6, generations=2)
    direct, via_csv = [], []
    SymbolicRegressor(data, config).run(direct.append)
    SymbolicRegressor(imported, config).run(via_csv.append)
    assert [(g.best.expression, g.best.fitness) for g in direct] == [(g.best.expression, g.best.fitness) for g in via_csv]
