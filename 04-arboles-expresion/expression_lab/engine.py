"""Parser de Pratt y árboles matemáticos. No utiliza eval ni ejecuta código."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import re

import numpy as np


class ExpressionError(ValueError):
    """Entrada inválida o cálculo fuera del dominio real."""


FUNCTIONS = {
    "sin": np.sin, "cos": np.cos, "tan": np.tan,
    "asin": np.arcsin, "acos": np.arccos, "atan": np.arctan,
    "sqrt": np.sqrt, "ln": np.log, "log": np.log,
    "log10": np.log10, "exp": np.exp, "abs": np.abs,
}
ALIASES = {"sen": "sin", "raiz": "sqrt", "arcsin": "asin", "arccos": "acos", "arctan": "atan"}
CONSTANTS = {"pi": math.pi, "e": math.e}
DISPLAY = {"*": "×", "/": "÷", "neg": "−", "pos": "+"}


@dataclass(frozen=True)
class DomainPolicy:
    """Ajuste explícito de raíces, sin ocultar su aplicación."""
    protected: bool = False


STRICT = DomainPolicy()


@dataclass(frozen=True)
class Node:
    id: int
    kind: str
    value: str
    children: tuple[Node, ...] = ()

    @property
    def label(self) -> str:
        return DISPLAY.get(self.value, self.value)


@dataclass(frozen=True)
class Step:
    node: Node
    expression: str
    substituted: str
    result: float | None
    error: str = ""
    adjustment: str = ""


def format_number(value: float) -> str:
    if value == 0:
        return "0"
    return f"{value:.10g}"


TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)|([A-Za-z_][A-Za-z_0-9]*)|(\*\*|[+\-*/%^()]))")


def tokenize(source: str) -> list[str]:
    source = source.strip().replace("π", "pi").replace("×", "*").replace("÷", "/").replace("−", "-")
    if not source:
        raise ExpressionError("Escribe una expresión, por ejemplo: (x + 2) * (x - 1).")
    if len(source) > 600:
        raise ExpressionError("La expresión supera los 600 caracteres. Divídela en partes.")
    tokens: list[str] = []
    position = 0
    while position < len(source):
        match = TOKEN.match(source, position)
        if not match:
            raise ExpressionError(f"Carácter no permitido en la posición {position + 1}: {source[position]!r}. Usa punto decimal.")
        value = next(group for group in match.groups() if group is not None).lower()
        value = ALIASES.get(value, value)
        value = "^" if value == "**" else value
        if value[0].isalpha() or value[0] == "_":
            if value not in FUNCTIONS and value not in CONSTANTS and not (len(value) == 1 and value.isalpha()):
                raise ExpressionError(f"Nombre desconocido: '{value}'. Usa variables de una letra o funciones como sin(x).")
        tokens.append(value)
        position = match.end()
    # 2x, 2(x+1), (x+1)(x-1), 2sin(x), pi x.
    expanded: list[str] = []
    for index, token in enumerate(tokens):
        if index:
            previous = tokens[index - 1]
            left = previous == ")" or previous in CONSTANTS or previous[0].isdigit() or previous[0] == "." or (previous.isalpha() and previous not in FUNCTIONS)
            right = token == "(" or token[0].isalnum() or token[0] == "."
            if (previous[0].isdigit() or previous[0] == ".") and (token[0].isdigit() or token[0] == "."):
                raise ExpressionError("Hay dos números consecutivos. Revisa el punto decimal o escribe un operador.")
            if left and right:
                expanded.append("*")
        expanded.append(token)
    return expanded


class Parser:
    def __init__(self, source: str):
        self.tokens = tokenize(source) + ["END"]
        self.position = 0
        self.next_id = 0

    def make(self, kind: str, value: str, *children: Node) -> Node:
        self.next_id += 1
        if self.next_id > 120:
            raise ExpressionError("El árbol supera los 120 nodos. Usa una expresión más corta.")
        return Node(self.next_id, kind, value, tuple(children))

    def pop(self) -> str:
        token = self.tokens[self.position]
        self.position += 1
        return token

    def parse(self) -> Node:
        try:
            node = self.expression(0, 0)
        except (RecursionError, IndexError) as exc:
            raise ExpressionError("Expresión incompleta o con demasiados paréntesis.") from exc
        if self.tokens[self.position] != "END":
            raise ExpressionError(f"Símbolo inesperado: '{self.tokens[self.position]}'. Revisa los paréntesis y operadores.")
        return node

    def expression(self, minimum: int, depth: int) -> Node:
        if depth > 40:
            raise ExpressionError("Demasiados niveles de anidación (máximo 40).")
        token = self.pop()
        if token in ("+", "-"):
            node = self.make("operator", "neg" if token == "-" else "pos", self.expression(25, depth + 1))
        elif token == "(":
            node = self.expression(0, depth + 1)
            if self.pop() != ")":
                raise ExpressionError("Falta cerrar un paréntesis ')'.")
        elif token in FUNCTIONS:
            if self.pop() != "(":
                raise ExpressionError(f"La función {token} requiere paréntesis: {token}(x).")
            child = self.expression(0, depth + 1)
            if self.pop() != ")":
                raise ExpressionError(f"Falta ')' en {token}(...).")
            node = self.make("function", token, child)
        elif token in CONSTANTS:
            node = self.make("constant", token)
        elif len(token) == 1 and token.isalpha():
            node = self.make("variable", token)
        else:
            try:
                number = float(token)
            except ValueError as exc:
                raise ExpressionError(f"Se esperaba un número, variable o función; se encontró '{token}'.") from exc
            if not math.isfinite(number):
                raise ExpressionError("El número es demasiado grande.")
            node = self.make("number", token)
        binding = {"+": (10, 11), "-": (10, 11), "*": (20, 21), "/": (20, 21), "%": (20, 21), "^": (30, 30)}
        while self.tokens[self.position] in binding:
            operator = self.tokens[self.position]
            left, right = binding[operator]
            if left < minimum:
                break
            self.pop()
            other = self.expression(right, depth + 1)
            node = self.make("operator", operator, node, other)
        return node


def parse_expression(source: str, max_height: int | None = None) -> Node:
    node = Parser(source).parse()
    if max_height is not None:
        validate_height(node, max_height)
    return node


def traversal(node: Node, order: str = "postorder") -> list[Node]:
    if order == "level":
        result = []
        queue = deque([node])
        while queue:
            current = queue.popleft()
            result.append(current)
            queue.extend(current.children)
        return result
    result: list[Node] = []
    def visit(current: Node) -> None:
        if order == "preorder":
            result.append(current)
        for index, child in enumerate(current.children):
            visit(child)
            if order == "inorder" and index == 0:
                result.append(current)
        if order == "postorder" or (order == "inorder" and not current.children):
            result.append(current)
    visit(node)
    return result


def variables(node: Node) -> list[str]:
    return sorted({n.value for n in traversal(node) if n.kind == "variable"})


def to_nary(node: Node) -> Node:
    """Agrupa solamente suma y producto; no cambia resta, división ni potencia."""
    children = tuple(to_nary(child) for child in node.children)
    if node.value in ("+", "*") and node.kind == "operator":
        flattened: list[Node] = []
        for child in children:
            flattened.extend(child.children if child.kind == "operator" and child.value == node.value else (child,))
        children = tuple(flattened)
    return Node(node.id, node.kind, node.value, children)


def infix(node: Node) -> str:
    if not node.children:
        return node.value
    if node.kind == "function":
        return f"{node.value}({infix(node.children[0])})"
    if node.value in ("neg", "pos"):
        return f"{'-' if node.value == 'neg' else '+'}({infix(node.children[0])})"
    return "(" + f" {node.value} ".join(infix(child) for child in node.children) + ")"


def apply_operator(node: Node, args: list, policy: DomainPolicy = STRICT):
    if node.kind == "function":
        if node.value == "sqrt" and policy.protected:
            return np.sqrt(np.abs(args[0]))
        # Tan(pi/2) es indefinida aunque el coseno flotante no sea exactamente cero.
        if node.value == "tan":
            result = np.tan(args[0])
            return np.where(np.abs(np.cos(args[0])) < 1e-12, np.nan, result)
        return FUNCTIONS[node.value](args[0])
    if node.value == "neg":
        return -args[0]
    if node.value == "pos":
        return args[0]
    result = args[0]
    for value in args[1:]:
        if node.value == "+": result = np.add(result, value)
        elif node.value == "-": result = np.subtract(result, value)
        elif node.value == "*": result = np.multiply(result, value)
        elif node.value == "/": result = np.divide(result, value)
        elif node.value == "%": result = np.remainder(result, value)
        elif node.value == "^": result = np.power(result, value)
    return result


def raw_evaluate(node: Node, environment: dict[str, float | np.ndarray], policy: DomainPolicy = STRICT):
    if node.kind == "number": return float(node.value)
    if node.kind == "constant": return CONSTANTS[node.value]
    if node.kind == "variable":
        if node.value not in environment:
            raise ExpressionError(f"Falta asignar un valor a {node.value}.")
        return environment[node.value]
    return apply_operator(node, [raw_evaluate(child, environment, policy) for child in node.children], policy)


def domain_error(node: Node) -> str:
    if node.value == "/": return "División entre cero. Cambia los valores de las variables."
    if node.value == "%": return "El módulo requiere un divisor distinto de cero."
    if node.value == "sqrt": return "La raíz cuadrada requiere un argumento mayor o igual a cero."
    if node.value in ("ln", "log", "log10"): return "El logaritmo requiere un argumento mayor que cero."
    if node.value in ("asin", "acos"): return "El argumento debe estar entre -1 y 1."
    if node.value == "tan": return "La tangente no está definida en este punto."
    return "Resultado fuera del dominio real o demasiado grande. Revisa los valores."


def evaluate(node: Node, environment: dict[str, float], policy: DomainPolicy = STRICT) -> float:
    args = [evaluate(child, environment, policy) for child in node.children]
    with np.errstate(all="ignore"):
        value = float(apply_operator(node, args, policy) if node.children else raw_evaluate(node, environment, policy))
    if not math.isfinite(value):
        raise ExpressionError(domain_error(node))
    return value


def evaluation_steps(node: Node, environment: dict[str, float], policy: DomainPolicy = STRICT) -> list[Step]:
    steps: list[Step] = []
    cache: dict[int, float] = {}
    for current in traversal(node):
        if not current.children:
            cache[current.id] = evaluate(current, environment, policy)
            continue
        args = [cache[child.id] for child in current.children]
        adjustment = ""
        display_args = list(args)
        if policy.protected:
            if current.value == "sqrt" and args[0] < 0:
                adjustment = f"Raíz negativa: se usa el absoluto de {format_number(args[0])}."
        if current.kind == "function":
            argument = format_number(args[0])
            if adjustment: argument = f"abs({argument})"
            substituted = f"{current.value}({argument})"
        elif current.value in ("neg", "pos"):
            substituted = f"{current.label}({format_number(args[0])})"
        else:
            substituted = f" {current.label} ".join(format_number(value) for value in display_args)
        with np.errstate(all="ignore"):
            result = float(apply_operator(current, args, policy))
        if not math.isfinite(result):
            steps.append(Step(current, infix(current), substituted, None, domain_error(current), adjustment))
            break
        cache[current.id] = result
        steps.append(Step(current, infix(current), substituted, result, adjustment=adjustment))
    if not steps:
        value = evaluate(node, environment, policy)
        steps.append(Step(node, infix(node), infix(node), value))
    return steps


def tree_height(node: Node) -> int:
    return 1 + max((tree_height(child) for child in node.children), default=0)


def validate_height(node: Node, maximum: int) -> None:
    if isinstance(maximum, bool) or not isinstance(maximum, int) or not 1 <= maximum <= 40:
        raise ExpressionError("La altura máxima debe ser un entero entre 1 y 40 niveles.")
    actual = tree_height(node)
    if actual > maximum:
        raise ExpressionError(f"El árbol binario tiene {actual} niveles y el máximo es {maximum}. Simplifica la expresión o aumenta la altura máxima.")


MAX_PLOT_SAMPLES = 20001


def sampling_grid(xmin: float, xmax: float, step: float | None = None, samples: int = 1801,
                  *, max_samples: int = MAX_PLOT_SAMPLES) -> np.ndarray:
    if type(max_samples) is not int or not 2 <= max_samples <= 100000:
        raise ExpressionError("El límite de muestras debe estar entre 2 y 100,000.")
    if not (math.isfinite(xmin) and math.isfinite(xmax)) or xmin >= xmax:
        raise ExpressionError("El límite izquierdo debe ser menor que el derecho.")
    if step is None:
        if isinstance(samples, bool) or not isinstance(samples, int) or not 2 <= samples <= max_samples:
            raise ExpressionError(f"Usa entre 2 y {max_samples:,} muestras.")
        return np.linspace(xmin, xmax, samples)
    if not math.isfinite(step) or step <= 0:
        raise ExpressionError("El paso de la gráfica debe ser un número mayor que cero.")
    ratio = (xmax - xmin) / step
    # Un intervalo decimal exacto puede quedar unas ULP por encima del límite.
    if math.isfinite(ratio) and math.isclose(ratio, max_samples - 1, rel_tol=0,
                                           abs_tol=math.ulp(float(max_samples - 1)) * 4):
        ratio = float(max_samples - 1)
    if not math.isfinite(ratio) or ratio > max_samples - 1:
        raise ExpressionError(f"El paso genera más de {max_samples:,} puntos. Aumenta el paso o reduce el intervalo.")
    if xmin + step == xmin:
        raise ExpressionError("El paso es demasiado pequeño para la precisión de este intervalo.")
    xs = xmin + np.arange(math.floor(ratio) + 1) * step
    tolerance = max(step * 1e-10, abs(np.spacing(max(abs(xmin), abs(xmax)))) * 4)
    if abs(xs[-1] - xmax) <= tolerance:
        xs[-1] = xmax
    else:
        xs = np.append(xs, xmax)
    return xs


def sample_curve(node: Node, variable: str, environment: dict[str, float], xmin: float, xmax: float, samples: int = 1801, policy: DomainPolicy = STRICT, step: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    xs = sampling_grid(xmin, xmax, step, samples)
    env = dict(environment)
    env[variable] = xs
    with np.errstate(all="ignore"):
        values = raw_evaluate(node, env, policy)
        ys = np.broadcast_to(np.asarray(values, dtype=float), xs.shape).copy()
        ys[~np.isfinite(ys)] = np.nan
        # Romper segmentos que cruzan polos; nunca unir ramas de 1/x o tan(x).
        for current in traversal(node):
            denominator = None
            if current.value == "/" and current.children:
                denominator = raw_evaluate(current.children[1], env, policy)
            elif current.value == "tan" and current.children:
                denominator = np.cos(raw_evaluate(current.children[0], env, policy))
            elif current.value == "^" and current.children and variable not in variables(current.children[1]):
                exponent = raw_evaluate(current.children[1], env, policy)
                if np.isfinite(exponent) and exponent < 0:
                    denominator = raw_evaluate(current.children[0], env, policy)
            if denominator is not None:
                ds = np.broadcast_to(np.asarray(denominator, dtype=float), xs.shape)
                crossings = (np.signbit(ds[:-1]) != np.signbit(ds[1:])) | (ds[:-1] == 0) | (ds[1:] == 0)
                indices = np.flatnonzero(crossings)
                ys[indices] = np.nan
                ys[indices + 1] = np.nan
            if current.value == "%" and current.children:
                # El resto tiene saltos al cambiar el cociente entero.
                numerator = raw_evaluate(current.children[0], env, policy)
                divisor = raw_evaluate(current.children[1], env, policy)
                quotients = np.broadcast_to(np.floor(np.divide(numerator, divisor)), xs.shape)
                jumps = np.isfinite(quotients[:-1]) & np.isfinite(quotients[1:]) & (quotients[:-1] != quotients[1:])
                ys[np.flatnonzero(jumps)] = np.nan
    return xs, ys
