"""Mutation operators for probe construction.

Project Context.md §5 makes the case: Mutation-based Consistency Testing and
SpecEval both build mismatched code/description pairs by perturbing real code,
and the reason it matters here is structural rather than aesthetic --

    the transcript cannot help, because the distractors did not exist until we
    made them.

A probe assembled from text already in the session can be answered by scrolling
back. A probe whose wrong answers were synthesised a second ago cannot. That
dissolves the shortcut problem instead of policing it, and the operator mix
doubles as a difficulty dial.

Every operator here produces code that still parses. A mutant that does not
compile is not a distractor, it is a giveaway.
"""

from __future__ import annotations

import ast
import random
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

__all__ = ["Mutant", "OPERATORS", "generate_mutants", "mutate_all"]


@dataclass(frozen=True)
class Mutant:
    """One perturbed version of a source file."""

    source: str
    operator: str
    description: str
    lineno: int | None = None

    def to_dict(self) -> dict:
        return {"operator": self.operator, "description": self.description,
                "lineno": self.lineno}


# --- operator implementations -------------------------------------------

_ARITH_SWAPS = {
    ast.Add: ast.Sub, ast.Sub: ast.Add,
    ast.Mult: ast.Div, ast.Div: ast.Mult,
    ast.FloorDiv: ast.Mult, ast.Mod: ast.Mult,
    ast.Pow: ast.Mult,
}

_COMPARE_SWAPS = {
    ast.Lt: ast.LtE, ast.LtE: ast.Lt,
    ast.Gt: ast.GtE, ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
    ast.Is: ast.IsNot, ast.IsNot: ast.Is,
    ast.In: ast.NotIn, ast.NotIn: ast.In,
}


def _arithmetic(tree: ast.AST) -> list[tuple[ast.AST, Callable[[], None], str, int | None]]:
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and type(node.op) in _ARITH_SWAPS:
            replacement = _ARITH_SWAPS[type(node.op)]
            out.append((
                node,
                _set_attr(node, "op", replacement()),
                f"{type(node.op).__name__} -> {replacement.__name__}",
                getattr(node, "lineno", None),
            ))
    return out


def _comparison(tree: ast.AST):
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare):
            continue
        for index, op in enumerate(node.ops):
            if type(op) not in _COMPARE_SWAPS:
                continue
            replacement = _COMPARE_SWAPS[type(op)]
            out.append((
                node,
                _set_list_item(node.ops, index, replacement()),
                f"comparison {type(op).__name__} -> {replacement.__name__}",
                getattr(node, "lineno", None),
            ))
    return out


def _constant(tree: ast.AST):
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant):
            continue
        value = node.value
        if isinstance(value, bool):
            new = not value
        elif isinstance(value, int):
            new = value + 1 if value != 1 else 2
        elif isinstance(value, float):
            new = value * 2 if value else 1.0
        elif isinstance(value, str) and value and len(value) < 40:
            new = value[::-1] if value[::-1] != value else value + "_"
        else:
            continue
        out.append((node, _set_attr(node, "value", new),
                    f"constant {value!r} -> {new!r}", getattr(node, "lineno", None)))
    return out


def _statement_deletion(tree: ast.AST):
    """Drop one statement from a body, keeping the body non-empty."""
    out = []
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            body = getattr(node, field, None)
            if not isinstance(body, list) or len(body) < 2:
                continue
            for index, statement in enumerate(body):
                if isinstance(statement, (ast.Return, ast.Raise)) and index == len(body) - 1:
                    continue  # deleting the trailing return changes the signature
                if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef,
                                          ast.ClassDef, ast.Import, ast.ImportFrom)):
                    # Deleting a whole definition is not a subtle distractor,
                    # it is a giveaway: the option is visibly half the length
                    # of the others and gets eliminated without being read.
                    continue
                out.append((
                    statement,
                    _delete_list_item(body, index),
                    f"deleted statement at line {getattr(statement, 'lineno', '?')}",
                    getattr(statement, "lineno", None),
                ))
    return out


def _if_else_flip(tree: ast.AST):
    """SpecEval's If-else Flip: negate the test and swap the branches."""
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.If) or not node.orelse:
            continue
        out.append((node, _flip_if(node), "if/else branches swapped and test negated",
                    getattr(node, "lineno", None)))
    return out


def _def_use_break(tree: ast.AST):
    """SpecEval's Def-use Break: a use site now reads a different binding."""
    out = []
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        params = [a.arg for a in func.args.args]
        if len(params) < 2:
            continue
        uses = [n for n in ast.walk(func)
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                and n.id in params]
        for use in uses:
            alternatives = [p for p in params if p != use.id]
            if not alternatives:
                continue
            replacement = alternatives[0]
            out.append((use, _set_attr(use, "id", replacement),
                        f"use of {use.id!r} rebound to {replacement!r}",
                        getattr(use, "lineno", None)))
    return out


def _name_shuffle(tree: ast.AST):
    """SpecEval's Name Shuffle: swap two parameter names in a signature."""
    out = []
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        args = func.args.args
        if len(args) < 2:
            continue
        out.append((func, _swap_args(args, 0, 1),
                    f"parameters {args[0].arg!r} and {args[1].arg!r} swapped",
                    getattr(func, "lineno", None)))
    return out


def _boolean(tree: ast.AST):
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.BoolOp):
            continue
        replacement = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        out.append((node, _set_attr(node, "op", replacement),
                    f"{type(node.op).__name__} -> {type(replacement).__name__}",
                    getattr(node, "lineno", None)))
    return out


#: name -> site collector. Ordered so the semantic operators come first; a
#: constant flip is the easiest distractor to spot and should not crowd out the
#: interesting ones when only a few mutants are wanted.
OPERATORS: dict[str, Callable[[ast.AST], list]] = {
    "arithmetic_operator_replacement": _arithmetic,
    "comparison_operator_replacement": _comparison,
    "def_use_break": _def_use_break,
    "if_else_flip": _if_else_flip,
    "constant_change": _constant,
    "boolean_operator_replacement": _boolean,
    "statement_deletion": _statement_deletion,
    "name_shuffle": _name_shuffle,
}


# --- mutation drivers ---------------------------------------------------

def mutate_all(source: str, operators: Sequence[str] | None = None) -> list[Mutant]:
    """Every distinct mutant this source admits, in operator order."""
    try:
        original = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return []
    try:
        baseline = ast.unparse(original)
    except (AttributeError, ValueError):
        return []

    names = list(operators) if operators else list(OPERATORS)
    out: list[Mutant] = []
    seen: set[str] = {baseline}

    for name in names:
        collector = OPERATORS.get(name)
        if collector is None:
            continue
        # Re-parse per site: applying a mutation edits the tree in place, and
        # the undo has to restore exactly the tree the next site was found on.
        site_count = len(collector(ast.parse(source)))
        for index in range(site_count):
            tree = ast.parse(source)
            sites = collector(tree)
            if index >= len(sites):
                break
            _node, apply_mutation, description, lineno = sites[index]
            apply_mutation()
            try:
                mutated = ast.unparse(ast.fix_missing_locations(tree))
            except (AttributeError, ValueError, RecursionError):
                continue
            if mutated in seen:
                continue
            try:
                ast.parse(mutated)
            except (SyntaxError, ValueError):
                continue  # never ship a distractor that does not compile
            seen.add(mutated)
            out.append(Mutant(source=mutated, operator=name,
                              description=description, lineno=lineno))
    return out


def generate_mutants(
    source: str,
    count: int = 3,
    seed: int = 0,
    operators: Sequence[str] | None = None,
) -> list[Mutant]:
    """Sample `count` distinct mutants, deterministically for a given seed.

    Sampling spreads across operators before taking a second mutant from any
    one of them, so three mutants of a file are three *kinds* of wrong rather
    than three constants nudged by one.
    """
    candidates = mutate_all(source, operators)
    if not candidates:
        return []

    by_operator: dict[str, list[Mutant]] = {}
    for mutant in candidates:
        by_operator.setdefault(mutant.operator, []).append(mutant)

    rng = random.Random(seed)
    for bucket in by_operator.values():
        rng.shuffle(bucket)

    order = sorted(by_operator)
    rng.shuffle(order)

    out: list[Mutant] = []
    while len(out) < count:
        progressed = False
        for name in order:
            bucket = by_operator[name]
            if not bucket:
                continue
            out.append(bucket.pop())
            progressed = True
            if len(out) == count:
                break
        if not progressed:
            break
    return out


# --- tiny in-place edit helpers (each returns an "apply" thunk) ----------

def _set_attr(node, attr, value):
    def apply_mutation():
        setattr(node, attr, value)
    return apply_mutation


def _set_list_item(items, index, value):
    def apply_mutation():
        items[index] = value
    return apply_mutation


def _delete_list_item(items, index):
    def apply_mutation():
        del items[index]
    return apply_mutation


def _flip_if(node):
    def apply_mutation():
        node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
        node.body, node.orelse = node.orelse, node.body
    return apply_mutation


def _swap_args(args, i, j):
    def apply_mutation():
        args[i].arg, args[j].arg = args[j].arg, args[i].arg
    return apply_mutation
