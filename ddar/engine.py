"""Build a Newclid solver for a DDARConfig.

engine "yuclid": Newclid's C++ engine (stock rules, AR on).
engine "python": Newclid's DDARN + SymPy AR with the configured rules. Newclid
3.0.1's Python engine needs several compatibility fixes here, without
modifying or monkeypatching Newclid:

1. Rules r34-r37, r52, r53, r60-r63 have premises like `diff A B C`, but
   Newclid only builds `diff` with 2 points. `diff A B C` means "pairwise
   distinct", so `prepare_rules` rewrites it as `diff A B, diff A C, diff B C`.
2. The AR length enumerator iterates a dict as if it held pairs.
   `ARDeductor` uses a corrected copy of it.
3. Rules that allow repeated points (r52, r53, ...) produce degenerate
   mappings such as `simtri e a d e a d`, which abort the whole rule.
   `SkipDegenerateMapper` skips them.
4. AR facts are stored without their premises; writing the proof then fails
   with "Could not find premises for AR deduction" when the cached fact is
   looked up. `complete_ar_traceback` makes the lookup fill them in.
"""

from __future__ import annotations

import itertools

import sympy as sp
from newclid.agent.ddarn import DDARN
from newclid.api import GeometricSolver, GeometricSolverBuilder
from newclid.deductors.sympy_ar import ar_predicates
from newclid.deductors.sympy_ar.algebraic_manipulator import SympyARDeductor
from newclid.numerical import close_enough
from newclid.predicate_types import PredicateArgument
from newclid.predicates._index import PredicateType
from newclid.problem import PredicateConstruction
from newclid.rule import Rule
from newclid.rule_matching.mapping_matcher import FilterMapper, MappingMatcher

from ddar.incidence import IncidenceProofState
from ddar.rule_config import DDARConfig


def prepare_rule(rule: Rule) -> Rule:
    """Split every `diff` with more than 2 points into pairwise `diff`s."""
    premises: list[str] = []
    for premise in rule.premises_txt:
        name, *points = premise.split()
        if name == "diff" and len(points) > 2:
            premises += [f"diff {a} {b}" for a, b in itertools.combinations(points, 2)]
        else:
            premises.append(premise)
    if len(premises) == len(rule.premises_txt):
        return rule
    return rule.model_copy(update={"premises_txt": tuple(premises)})


_TRIANGLE_FACTS = {"contri", "contrir"}
_CONSTANT_PREDICATES = {
    PredicateType.CONSTANT_ANGLE,
    PredicateType.CONSTANT_LENGTH,
    PredicateType.CONSTANT_RATIO,
    PredicateType.SQUARED_CONSTANT_LENGTH,
    PredicateType.SQUARED_CONSTANT_RATIO,
}
_NATIVE_EQUATIONS = {PredicateType.ANGLE_EQUATION, PredicateType.LENGTH_EQUATION}


class SkipDegenerateMapper(FilterMapper):
    """FilterMapper that drops mappings giving an invalid premise or conclusion.

    It also matches rules whose only symbolic premise is a congruent-triangle
    fact (r77, r78), which Newclid's matcher cannot index (it raises
    "Unknown predicate: CONTRI_REFLECT"): each stored `contri A B C P Q R` is
    mapped directly, under the 6 ways of relabelling both triangles together.
    """

    def mappings(self, rule, points, proof):
        premises = rule.premises
        parts = premises + rule.conclusions
        if any(part.name in _NATIVE_EQUATIONS for part in parts):
            return  # Newclid's Python predicate factory cannot build these equations.
        literals = {}
        for part in parts:
            for index, arg in enumerate(part.variables):
                if arg[0].isalpha():  # Same classification as Newclid's Rule.variables.
                    continue
                if part.name not in _CONSTANT_PREDICATES or index != len(part.variables) - 1:
                    return
                literals[arg] = PredicateArgument(arg)
        if any(part.name in _TRIANGLE_FACTS for part in premises):
            candidates = self._triangle_mappings(rule, proof)
        else:
            candidates = super().mappings(rule, points, proof)
        for mapping in candidates:
            if literals:
                if any(key in mapping and mapping[key] != value for key, value in literals.items()):
                    continue
                mapping = mapping | literals
            try:
                for part in parts:
                    PredicateConstruction.from_predicate_type_and_args(
                        PredicateType(part.name), tuple(mapping[v] for v in part.variables)
                    )
            except (ValueError, KeyError):
                continue
            yield mapping

    @staticmethod
    def _triangle_mappings(rule, proof):
        triangle = [p for p in rule.premises if p.name in _TRIANGLE_FACTS]
        if len(triangle) != 1 or len(rule.premises) != 1:
            return  # no such rule in Newclid 3.0.1 besides r77/r78
        premise = triangle[0]
        wanted = PredicateType(premise.name)
        for predicate in list(proof.graph.hyper_graph):
            if predicate.predicate_type != wanted:
                continue
            tokens = predicate.to_tokens()
            first, second = tokens[:3], tokens[3:6]
            for order in itertools.permutations(range(3)):
                values = [first[i] for i in order] + [second[i] for i in order]
                yield dict(zip(premise.variables, values))


def enumerate_lconsts(table):
    """Newclid's ar_predicates.enumerate_lconsts, iterating `.items()`."""
    for segment, expected_length in list(table.expected_lconsts.items()):
        subbed_in = table.inner_table.substitute_in_existing_expressions(segment)
        if subbed_in.free_symbols:
            continue
        length = sp.exp(subbed_in)
        if not close_enough(float(length), expected_length):
            ar_predicates.LOGGER.error(f"Length {length} is not equal to expected length {expected_length}")
        p0, p1 = table.sympy_symbol_to_str_symbol[segment]
        points = tuple(PredicateArgument(pt.name) for pt in (p0, p1))
        length_arg = PredicateArgument(ar_predicates.fraction_to_ratio(ar_predicates.get_quotient(length)))
        yield (
            PredicateConstruction.from_predicate_type_and_args(
                PredicateType.CONSTANT_LENGTH, points + (length_arg,)
            ),
            segment,
        )


class ARDeductor(SympyARDeductor):
    """Keep the selected angle/ratio tables for both lookups and enumeration."""

    def __init__(self, mode="all") -> None:
        super().__init__()
        if mode not in ("all", "angles", "ratios"):
            raise ValueError(f"No AR deductor for mode {mode!r}")
        self.mode = mode
        if mode == "ratios":
            self.angle_enumerators = []
        self.ratio_enumerators = [] if mode == "angles" else [
            enumerate_lconsts if f is ar_predicates.enumerate_lconsts else f
            for f in self.ratio_enumerators
        ]

    def _table_for_predicate(self, predicate):
        # Upstream uses this same dispatch to ingest, query and explain facts.
        table = super()._table_for_predicate(predicate)
        if self.mode == "angles" and table is self.rtable:
            return None
        if self.mode == "ratios" and table is self.atable:
            return None
        return table


class _ARTracebackGraph(dict):
    """The predicate -> justification map, filling in AR premises when a fact is looked up."""

    def __init__(self, data, deductor, symbols):
        super().__init__(data)
        self._deductor, self._symbols = deductor, symbols

    def _complete(self, justification):
        from newclid.justifications.justification import ARDeduction

        if isinstance(justification, ARDeduction) and justification.ar_premises is None:
            try:
                justification.ar_premises = self._deductor.justify_predicate(
                    justification.predicate, self._symbols).ar_premises
            except ValueError:
                pass  # leave it; Newclid reports the missing premises as before
        return justification

    def get(self, key, default=None):
        return self._complete(super().get(key, default))

    def __getitem__(self, key):
        return self._complete(super().__getitem__(key))


def complete_ar_traceback(solver) -> None:
    """Call after solver.run() and before writing the proof (Python engine with AR)."""
    state = solver.proof_state
    deductor = next((d for d in getattr(state, "deductors", []) if isinstance(d, SympyARDeductor)), None)
    graph = state.graph
    if deductor is not None and not isinstance(graph.hyper_graph, _ARTracebackGraph):
        graph.hyper_graph = _ARTracebackGraph(graph.hyper_graph, deductor, state.symbols)


def build_solver(problem_setup, config: DDARConfig, seed: int = 0):
    """GeometricSolver for `problem_setup`, using only the enabled rules."""
    if config.engine == "yuclid":
        from py_yuclid.api_default import HEDefault

        builder = GeometricSolverBuilder(rng=seed, api_default=HEDefault())
        return builder.with_rules(config.rules()).build(problem_setup)
    proof = IncidenceProofState(
        problem=problem_setup,
        rule_matcher=MappingMatcher(SkipDegenerateMapper()),
        deductors=[ARDeductor("all" if config.ar is True else config.ar)] if config.ar else [],
        rng=seed,
    )
    return GeometricSolver(proof, [prepare_rule(r) for r in config.rules()], DDARN())
