"""Biblioteca de operaciones y generación aleatoria con altura acotada."""
from __future__ import annotations

from dataclasses import dataclass
import random

from .engine import DomainPolicy, STRICT, ExpressionError, Node, evaluate, infix, parse_expression


@dataclass(frozen=True)
class Operation:
    key: str
    name: str
    syntax: str
    example: str
    description: str
    arity: int

    def template(self, argument: str = "x") -> str:
        if self.arity == 1:
            return f"{self.key}({argument})"
        return f"({argument} {self.key} 2)"


OPERATIONS = (
    Operation("+", "Suma", "a + b", "x + 2", "Suma los dos operandos.", 2),
    Operation("-", "Resta", "a - b", "x - 2", "Resta el segundo operando al primero.", 2),
    Operation("*", "Multiplicación", "a * b", "3 * x", "Multiplica los dos operandos. También admite 3x.", 2),
    Operation("/", "División", "a / b", "x / 2", "El divisor debe ser distinto de cero.", 2),
    Operation("%", "Módulo (resto)", "a % b", "7 % 3", "Resto de la división: 7 % 3 = 1. Con negativos, tiene el signo del divisor. El divisor no puede ser cero.", 2),
    Operation("^", "Potencia", "a ^ b", "x ^ 2", "Eleva la base al exponente. También acepta **. Se asocia a la derecha.", 2),
    Operation("sqrt", "Raíz cuadrada", "sqrt(a)", "sqrt(x)", "Aplica la validación seleccionada: valor absoluto o dominio real estricto. Alias: raiz.", 1),
    Operation("ln", "Logaritmo natural", "ln(a)", "ln(x)", "Logaritmo de base e. Requiere un argumento positivo.", 1),
    Operation("log", "Logaritmo (alias)", "log(a)", "log(x)", "Equivale a ln(a), logaritmo natural de base e.", 1),
    Operation("log10", "Logaritmo base 10", "log10(a)", "log10(x)", "Requiere un argumento positivo.", 1),
    Operation("sin", "Seno", "sin(a)", "sin(x)", "Ángulo en radianes. También acepta sen(a).", 1),
    Operation("cos", "Coseno", "cos(a)", "cos(x)", "Ángulo en radianes.", 1),
    Operation("tan", "Tangente", "tan(a)", "tan(x)", "Ángulo en radianes. Indefinida en pi/2 + k*pi.", 1),
    Operation("asin", "Arcoseno", "asin(a)", "asin(0.5)", "El argumento debe estar entre -1 y 1; resultado en radianes.", 1),
    Operation("acos", "Arcocoseno", "acos(a)", "acos(0.5)", "El argumento debe estar entre -1 y 1; resultado en radianes.", 1),
    Operation("atan", "Arcotangente", "atan(a)", "atan(x)", "Resultado en radianes.", 1),
    Operation("exp", "Exponencial", "exp(a)", "exp(x)", "Calcula e elevado al argumento. Valores grandes pueden desbordar.", 1),
    Operation("abs", "Valor absoluto", "abs(a)", "abs(x)", "Devuelve la magnitud no negativa del argumento.", 1),
)
BY_KEY = {operation.key: operation for operation in OPERATIONS}
DEFAULT_OPERATIONS = frozenset({"+", "-", "*", "/", "%", "^", "sqrt", "ln", "sin", "cos", "tan"})


def generate_expression(selected: list[str], max_height: int, environment: dict[str, float] | None = None,
                        policy: DomainPolicy = STRICT, rng: random.Random | None = None) -> str:
    """Genera solo operaciones autorizadas; el resultado es finito en los valores actuales.

    La altura es la del árbol binario original (hoja = 1), no la distribución
    gráfica ni el árbol n-ario. Se mantienen los límites del parser.
    """
    if isinstance(max_height, bool) or not isinstance(max_height, int) or not 1 <= max_height <= 15:
        raise ExpressionError("El generador admite entre 1 y 15 niveles de altura máxima.")
    if not selected:
        raise ExpressionError("Selecciona al menos una operación en la Biblioteca para generar una expresión.")
    if any(key not in BY_KEY for key in selected):
        raise ExpressionError("La selección contiene una operación desconocida.")
    choices = [BY_KEY[key] for key in dict.fromkeys(selected)]
    rng = rng or random.Random()
    env = dict(environment or {})
    env.setdefault("x", 2.0)
    if max_height == 1:
        return rng.choice(["x", *map(str, range(1, 10))])
    next_id = 0

    def make(kind: str, value: str, *children: Node):
        nonlocal next_id
        next_id += 1
        return Node(next_id, kind, value, tuple(children))

    def leaf(force_x: bool):
        value = "x" if force_x or rng.random() < 0.25 else str(rng.randint(1, 9))
        return make("variable" if value == "x" else "number", value)

    def build(height: int, budget: int, force_x: bool, force_operation: bool = False):
        available = [op for op in choices if op.arity + 1 <= budget]
        if height <= 1 or not available or (not force_operation and rng.random() < 0.28):
            return leaf(force_x)
        op = rng.choice(available)
        if op.arity == 1:
            return make("function", op.key, build(height - 1, budget - 1, force_x))
        if op.key in ("/", "%", "^"):
            left = build(height - 1, budget - 2, force_x)
            right = make("number", str(rng.randint(2, 4) if op.key == "^" else rng.randint(1, 9)))
        else:
            left_budget = rng.randint(1, budget - 2)
            left = build(height - 1, left_budget, force_x)
            right = build(height - 1, budget - 1 - left_budget, False)
        return make("operator", op.key, left, right)

    for attempt in range(160):
        next_id = 0
        height = rng.randint(2, max_height) if max_height > 1 else 1
        root = build(height, min(95, 2 ** min(max_height, 7) - 1), attempt < 120, True)
        source = infix(root)
        try:
            parsed = parse_expression(source, max_height=max_height)
            evaluate(parsed, env, policy)
        except ExpressionError:
            continue
        return source
    # Incluso con x fuera del dominio (por ejemplo, asin(x) con x=2), una
    # expresión constante de la misma biblioteca ofrece una salida válida.
    fallback = list(choices)
    rng.shuffle(fallback)
    for operation in fallback:
        source = operation.template("1")
        parsed = parse_expression(source, max_height=max_height)
        try:
            evaluate(parsed, env, policy)
            return source
        except ExpressionError:
            continue
    raise ExpressionError("No se encontró una combinación válida. Cambia los valores, la altura o las operaciones seleccionadas.")
