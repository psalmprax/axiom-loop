"""Changes of variable that make a nonlinear equation linear (workstream W11).

For x' = f(x) the search looks for u = phi(x), from a small family, such that
u' = a u + b with constants a and b. A hit is proved symbolically and gives the
solution in closed form. An empty result only means: none in this family.
"""
import sympy as sp

from .verdict import Verdict


def family(x):
    powers = [sp.Rational(p) for p in (-3, -2, -1, 2, 3)] + [sp.Rational(-1, 2), sp.Rational(1, 2)]
    return {**{f"x**({p})": x ** p for p in powers}, "log(x)": sp.log(x), "exp(-x)": sp.exp(-x), "exp(x)": sp.exp(x)}


def linearize(rate, x, candidates=None):
    """All phi in the family with d(phi)/dt affine in phi. Returns [dict(name, phi, a, b, verdict)]."""
    found = []
    for name, phi in (candidates or family(x)).items():
        flow = sp.diff(phi, x) * rate
        a, b = sp.symbols("_a _b")
        points = [sp.Rational(2), sp.Rational(3)]
        solution = sp.solve([flow.subs(x, p) - a * phi.subs(x, p) - b for p in points], [a, b], dict=True)
        if not solution:
            continue
        slope, shift = sp.simplify(solution[0][a]), sp.simplify(solution[0][b])
        left = sp.simplify(sp.expand_log(flow - slope * phi - shift, force=True))
        if slope.has(x) or shift.has(x) or left != 0:
            continue
        found.append(dict(name=name, phi=phi, a=slope, b=shift,
                          verdict=Verdict("proved", f"d/dt of {name} equals a*u + b symbolically, for x > 0")))
    return found


def closed_form(rate, x, x0, t, candidates=None):
    """Solve x' = f(x), x(0) = x0, through the first linearizing change of variable.

    Returns (x(t), Verdict), with the solution checked by substitution into the equation."""
    for hit in linearize(rate, x, candidates):
        u0 = hit["phi"].subs(x, x0)
        a, b = hit["a"], hit["b"]
        u = u0 + b * t if a == 0 else (u0 + b / a) * sp.exp(a * t) - b / a
        back = sp.solve(sp.Eq(hit["phi"], sp.Symbol("_u")), x)
        for inverse in back:
            solution = sp.simplify(inverse.subs(sp.Symbol("_u"), u))
            start = sp.simplify(solution.subs(t, 0) - x0)
            left = sp.simplify(sp.diff(solution, t) - rate.subs(x, solution))
            if start == 0 and left == 0:
                return solution, Verdict("proved", f"substituted into the equation; via u = {hit['name']}")
    return None, Verdict("refuted", "no change of variable in the family makes the equation linear")
