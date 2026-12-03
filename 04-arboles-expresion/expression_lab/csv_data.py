"""CSV de observaciones, comparación de funciones y exportación de fórmulas."""
from __future__ import annotations

import csv
from dataclasses import dataclass
import io
import json
import math
from pathlib import Path

import numpy as np

from .engine import DomainPolicy, ExpressionError, Node, parse_expression, raw_evaluate, tree_height, variables, sampling_grid

MAX_DATA_POINTS = 100000
MAX_FORMULAS = 500
MAX_FILE_BYTES = 8_000_000


@dataclass(frozen=True)
class Dataset:
    x: np.ndarray
    y: np.ndarray
    name: str = "Datos CSV"

    @classmethod
    def create(cls, x, y, name="Datos CSV"):
        try:
            xs, ys = np.array(x, dtype=float), np.array(y, dtype=float)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ExpressionError("Las columnas x e y deben contener números reales.") from exc
        if xs.ndim != 1 or ys.ndim != 1 or xs.size != ys.size or not 1 <= xs.size <= MAX_DATA_POINTS:
            raise ExpressionError(f"Se requieren entre 1 y {MAX_DATA_POINTS:,} pares de valores x,y.")
        if not np.isfinite(xs).all() or not np.isfinite(ys).all():
            raise ExpressionError("Los datos no admiten valores vacíos, NaN ni infinitos.")
        xs.setflags(write=False)
        ys.setflags(write=False)
        return cls(xs, ys, str(name)[:160])

    def to_dict(self):
        return {"x": self.x.tolist(), "y": self.y.tolist(), "name": self.name}


@dataclass(frozen=True)
class Comparison:
    predictions: np.ndarray
    residuals: np.ndarray
    mse: float
    nmse: float | None
    rmse: float
    note: str = ""
    r2: float | None = None
    normalization: str = "energy"


@dataclass(frozen=True)
class FormulaRecord:
    name: str
    expression: str
    environment: dict[str, float]
    variable: str = "x"
    protected: bool = True

    def to_dict(self):
        return {"name": self.name, "expression": self.expression, "environment": dict(self.environment),
                "variable": self.variable, "protected": self.protected}

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict): raise ExpressionError("Registro de fórmula inválido.")
        source = data.get("expression")
        if not isinstance(source, str): raise ExpressionError("Expresión de fórmula inválida.")
        root = parse_expression(source, max_height=15)
        name = data.get("name", "Fórmula")
        axis = data.get("variable", "x")
        protected = data.get("protected", True)
        env = data.get("environment", {})
        if not isinstance(name, str) or not name.strip() or len(name) > 80:
            raise ExpressionError("Nombre de fórmula inválido.")
        if not isinstance(axis, str) or axis not in (variables(root) or ["x"]):
            raise ExpressionError("Variable de fórmula inválida.")
        if not isinstance(protected, bool) or not isinstance(env, dict):
            raise ExpressionError("Configuración de fórmula inválida.")
        try:
            values = {key: float(env[key]) for key in variables(root)}
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ExpressionError("Faltan valores de los parámetros de la fórmula.") from exc
        if not all(math.isfinite(value) and abs(value) <= 1e6 for value in values.values()):
            raise ExpressionError("Parámetros de fórmula fuera de los límites permitidos.")
        return cls(name, source, values, axis, protected)


def read_xy_csv(path: str | Path) -> Dataset:
    path = Path(path)
    with path.open("rb") as stream:
        raw = stream.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES: raise ExpressionError("El CSV supera el límite de 8 MB.")
    try:
        text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    except UnicodeError:
        text = raw.decode("cp1252")
    if not text.strip(): raise ExpressionError("El CSV está vacío.")
    try:
        dialect = csv.Sniffer().sniff(text[:8192], delimiters=",;\t")
        delimiter = dialect.delimiter
    except csv.Error:
        first_line = next((line for line in text.splitlines() if line.strip()), "")
        delimiter = ";" if ";" in first_line else ("\t" if "\t" in first_line else ",")
    xs, ys = [], []
    first_record = True
    try:
        reader = csv.reader(io.StringIO(text), delimiter=delimiter, strict=True)
        for row in reader:
            if not row or all(not value.strip() for value in row): continue
            if len(row) < 2: raise ExpressionError(f"Fila {reader.line_num}: se necesitan al menos dos columnas (x,y).")
            cells = [value.strip() for value in row[:2]]
            if first_record and [value.casefold() for value in cells] == ["x", "y"]:
                first_record = False
                continue
            first_record = False
            try:
                pair = [float(value.replace(",", ".") if delimiter != "," and "." not in value else value) for value in cells]
            except ValueError as exc:
                raise ExpressionError(f"Fila {reader.line_num}: x e y deben ser números. El encabezado opcional es x,y.") from exc
            if not all(math.isfinite(value) for value in pair):
                raise ExpressionError(f"Fila {reader.line_num}: no se admiten NaN ni infinitos.")
            xs.append(pair[0])
            ys.append(pair[1])
            if len(xs) > MAX_DATA_POINTS: raise ExpressionError(f"El CSV supera los {MAX_DATA_POINTS:,} puntos.")
    except csv.Error as exc:
        raise ExpressionError(f"El archivo tiene un formato CSV inválido: {exc}") from exc
    return Dataset.create(xs, ys, path.name)


def predict_dataset(root: Node, dataset: Dataset, environment: dict[str, float], variable: str, policy: DomainPolicy):
    env = dict(environment)
    env[variable] = dataset.x
    with np.errstate(all="ignore"):
        predicted = np.broadcast_to(np.asarray(raw_evaluate(root, env, policy), dtype=float), dataset.x.shape).copy()
    return predicted


def compare_dataset(root: Node, dataset: Dataset, environment: dict[str, float], variable: str = "x", policy: DomainPolicy = DomainPolicy(), normalization: str = "energy") -> Comparison:
    if normalization not in ("energy", "variance"):
        raise ExpressionError("Normalización NMSE desconocida.")
    predicted = predict_dataset(root, dataset, environment, variable, policy)
    invalid = np.flatnonzero(~np.isfinite(predicted))
    if invalid.size:
        raise ExpressionError(f"La función no tiene valor real finito en {invalid.size} de {dataset.x.size} puntos (primer x={dataset.x[invalid[0]]:.10g}). No se omiten observaciones.")
    with np.errstate(all="ignore"):
        residuals = predicted - dataset.y
        mse = float(np.mean(np.square(residuals)))
        variance = float(np.var(dataset.y, ddof=0))
        energy = float(np.mean(np.square(dataset.y)))
    if not all(math.isfinite(value) for value in (mse, variance, energy)):
        raise ExpressionError("Los valores son demasiado grandes para calcular las métricas con precisión.")
    denominator = energy if normalization == "energy" else variance
    nmse = mse / denominator if denominator > 0 else None
    r2 = 1 - mse / variance if variance > 0 else None
    if nmse is not None and not math.isfinite(nmse):
        raise ExpressionError("El denominador es demasiado pequeño para calcular NMSE con precisión.")
    if r2 is not None and not math.isfinite(r2): r2 = None
    notes = []
    if nmse is None: notes.append("NMSE no definida: el denominador es cero.")
    if r2 is None: notes.append("R² no definido: y no tiene variación.")
    return Comparison(predicted, residuals, mse, nmse, math.sqrt(mse), " ".join(notes), r2, normalization)


def write_formulas_csv(path: str | Path, records: list[FormulaRecord], dataset: Dataset | None = None, normalization: str = "energy"):
    if not records: raise ExpressionError("Agrega al menos una fórmula para exportar.")
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["nombre", "formula", "variable", "parametros", "raices", "altura", "mse", "nmse", "rmse", "r2", "normalizacion_nmse", "estado"])
        for record in records:
            root = parse_expression(record.expression, max_height=15)
            metrics = ["", "", "", ""]
            state = "Sin datos CSV"
            if dataset is not None:
                try:
                    score = compare_dataset(root, dataset, record.environment, record.variable, DomainPolicy(record.protected), normalization)
                    metrics = [format(score.mse, ".17g"), "" if score.nmse is None else format(score.nmse, ".17g"), format(score.rmse, ".17g"), "" if score.r2 is None else format(score.r2, ".17g")]
                    state = score.note or "OK"
                except ExpressionError as exc: state = str(exc)
            writer.writerow([record.name, record.expression, record.variable, json.dumps(record.environment, ensure_ascii=False, sort_keys=True),
                             "absoluto" if record.protected else "estricto", tree_height(root), *metrics, normalization, state])


BOARD_EXPRESSION = "6.87 + 11*cos(7.23*x^3)"


def formula_dataset(source: str, xmin: float, xmax: float, step: float,
                    policy: DomainPolicy = DomainPolicy()) -> Dataset:
    """Convierte una función en observaciones sintéticas, sin aportar un genotipo."""
    source = source.strip()
    if not source: raise ExpressionError("Escribe la función que generará los puntos objetivo.")
    if "=" in source:
        left, source = source.split("=", 1)
        if "".join(left.lower().split()) not in ("y", "f(x)"):
            raise ExpressionError("Usa y = expresión, f(x) = expresión o escribe solo la expresión.")
    root = parse_expression(source, max_height=15)
    if variables(root) not in ([], ["x"]):
        raise ExpressionError("La función objetivo solo admite x; sustituye los otros parámetros por números.")
    if max(abs(xmin), abs(xmax)) > 1e6:
        raise ExpressionError("El intervalo debe estar entre -1,000,000 y 1,000,000.")
    xs = sampling_grid(xmin, xmax, step, max_samples=MAX_DATA_POINTS)
    with np.errstate(all="ignore"):
        ys = np.broadcast_to(np.asarray(raw_evaluate(root, {"x": xs}, policy), dtype=float), xs.shape)
    invalid = np.flatnonzero(~np.isfinite(ys))
    if invalid.size:
        raise ExpressionError(f"La función falla en {invalid.size:,} puntos (primer x={xs[invalid[0]]:.10g}). Cambia la función, el intervalo o la validación; no se omiten puntos.")
    mode = "raíz con absoluto" if policy.protected else "dominio estricto"
    return Dataset.create(xs, ys, f"Fórmula · {source.strip()} · {mode} (datos sintéticos)")


def board_dataset() -> Dataset:
    """Datos sintéticos de la referencia del pizarrón; incluye ambos extremos."""
    x = np.linspace(-10, 10, 20001)
    return Dataset.create(x, 6.87 + 11 * np.cos(7.23 * x**3), "Pizarrón · datos sintéticos")


def write_dataset_csv(path: str | Path, dataset: Dataset):
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["x", "y"])
        writer.writerows(zip(dataset.x, dataset.y))


def write_comparison_csv(path: str | Path, record: FormulaRecord, dataset: Dataset):
    root = parse_expression(record.expression, max_height=15)
    predicted = predict_dataset(root, dataset, record.environment, record.variable, DomainPolicy(record.protected))
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["x", "y", "prediccion", "error", "error_cuadrado", "formula", "raices", "estado"])
        for x, y, estimate in zip(dataset.x, dataset.y, predicted):
            with np.errstate(all="ignore"):
                residual, squared = np.float64(estimate - y), np.square(estimate - y)
            valid = np.isfinite(estimate) and np.isfinite(residual) and np.isfinite(squared)
            details = [format(value, ".17g") for value in (estimate, residual, squared)] if valid else ["", "", ""]
            writer.writerow([format(x, ".17g"), format(y, ".17g"), *details, record.expression,
                             "absoluto" if record.protected else "estricto", "OK" if valid else "Fuera del dominio o rango numérico"])
