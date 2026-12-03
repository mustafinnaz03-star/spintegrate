"""Evaluate numeric MF formulas without executing Python supplied by the user."""
import ast
from dataclasses import dataclass
import re

import numpy as np


BINARY = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply,
          ast.Div: np.divide, ast.Pow: np.power}
UNARY = {ast.UAdd: np.positive, ast.USub: np.negative}
FUNCTIONS = {'abs': np.abs, 'sqrt': np.sqrt, 'ln': np.log, 'log10': np.log10, 'exp': np.exp}


@dataclass(frozen=True)
class MFFormula:
    name: str
    expression: str


def column_alias(index):
    """Convert a zero-based index to A, B, …, Z, AA, AB, …"""
    if index < 0:
        raise ValueError('Column index must be nonnegative.')
    parts = []
    index += 1
    while index:
        index, remainder = divmod(index-1, 26)
        parts.append(chr(ord('A') + remainder))
    return ''.join(reversed(parts))


def _finite_operation(function, *values):
    result = function(*values)
    valid = np.isfinite(result)
    for value in values:
        valid = valid & np.isfinite(value)
    return np.where(valid, result, np.nan)


def compile_formula(expression, aliases):
    """Return referenced aliases and an array-valued function for a small arithmetic grammar."""
    text = expression.strip().removeprefix('=').lstrip()
    if not text or len(text) > 256:
        raise ValueError('Введите формулу длиной от 1 до 256 символов.')
    text = re.sub(r'(?<=\d),(?=\d)', '.', text.replace('^', '**').replace('−', '-'))
    try:
        tree = ast.parse(text, mode='eval')
    except SyntaxError as exc:
        raise ValueError('Проверьте формулу, скобки и знаки операций.') from exc

    known = set(aliases)
    references = set()

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = float(node.value)
            if np.isfinite(value):
                return lambda _data: value
        if isinstance(node, ast.Name):
            alias = node.id.upper()
            if alias not in known:
                raise ValueError(f'Неизвестный столбец: {node.id}')
            references.add(alias)
            return lambda data: data[alias]
        if isinstance(node, ast.BinOp) and type(node.op) in BINARY:
            left, right = visit(node.left), visit(node.right)
            function = BINARY[type(node.op)]
            return lambda data: _finite_operation(function, left(data), right(data))
        if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY:
            argument = visit(node.operand)
            function = UNARY[type(node.op)]
            return lambda data: _finite_operation(function, argument(data))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and len(node.args) == 1 and not node.keywords and node.func.id.lower() in FUNCTIONS):
            argument = visit(node.args[0])
            function = FUNCTIONS[node.func.id.lower()]
            return lambda data: _finite_operation(function, argument(data))
        raise ValueError('В формуле допустимы буквы столбцов, числа, + − * / ^ и функции abs, sqrt, ln, log10, exp.')

    program = visit(tree.body)
    if not references:
        raise ValueError('Укажите в формуле хотя бы один столбец.')

    def evaluate(data):
        with np.errstate(all='ignore'):
            return program(data)

    return frozenset(references), evaluate
