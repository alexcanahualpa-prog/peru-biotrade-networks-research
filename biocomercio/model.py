"""Decisión de exportar, bienestar y ejemplos con parámetros ilustrativos."""

from fractions import Fraction
from math import isfinite
from numbers import Integral, Real


def optimum(A, c, sigma, f):
    """Óptimo condicional y participación estricta; exacto si sigma es entero."""
    A, c, sigma, f = map(Fraction, (A, c, sigma, f))
    if A <= 0 or c <= 0 or sigma <= 1 or f < 0:
        raise ValueError("La demanda y el costo marginal deben ser positivos, sigma > 1 y f >= 0.")
    mu = sigma / (sigma - 1)
    price = mu * c
    if sigma.denominator == 1:
        quantity = A * price ** (-int(sigma))
    else:
        quantity = A * float(price) ** (-float(sigma))
    revenue = price * quantity
    variable_profit = revenue / sigma
    active = variable_profit > f
    return {
        "mu": mu,
        "p": price,
        "q_conditional": quantity,
        "r_conditional": revenue,
        "V": variable_profit,
        "active": active,
        "q": quantity if active else Fraction(0),
        "r": revenue if active else Fraction(0),
        "profit": max(Fraction(0), variable_profit - f),
        "f_used": f if active else Fraction(0),
    }


def aggregate(A, costs, sigma, f):
    decisions = [optimum(A, c, sigma, f) for c in costs]
    value = sum(decision["r"] for decision in decisions)
    quantity = sum(decision["q"] for decision in decisions)
    return {
        "decisions": decisions,
        "X": value,
        "Q": quantity,
        "unit_value": value / quantity if quantity else None,
        "profits": sum(decision["profit"] for decision in decisions),
        "fixed_resources": sum(decision["f_used"] for decision in decisions),
        "active": sum(decision["active"] for decision in decisions),
    }


def concentration_example(case="A"):
    if case == "A":
        demand = (90, 10, Fraction(1, 10))
        fixed = (6, 2, Fraction(3, 40))
    elif case == "B":
        demand = (90, 10, 20)
        fixed = (12, Fraction(3, 4), 15)
    else:
        raise ValueError("El caso debe ser A o B.")
    costs = (Fraction(1, 2), 5)
    result = []
    for stage, reduction in (("before", Fraction(1)), ("after", Fraction(1, 2))):
        values = [
            aggregate(A, costs, 2, f * reduction)["X"]
            for A, f in zip(demand, fixed, strict=True)
        ]
        total = sum(values)
        result.append({
            "case": case,
            "stage": stage,
            "values": values,
            "degree": sum(value > 0 for value in values),
            "hhi": sum((value / total) ** 2 for value in values),
            "focal_share": values[0] / total,
        })
    return result


def adoption(A, c, sigma, f, theta, kappa, h):
    if theta <= 0 or kappa <= 0 or h < 0:
        raise ValueError("theta y kappa deben ser positivos, y h no negativo.")
    conventional = optimum(A, c, sigma, f)
    standard = optimum(Fraction(A) * Fraction(theta), Fraction(c) * Fraction(kappa),
                       sigma, Fraction(f) + Fraction(h))
    return {
        "conventional": conventional,
        "standard": standard,
        "adopt": standard["profit"] > conventional["profit"],
        "chosen_profit": max(conventional["profit"], standard["profit"]),
    }


def welfare(A, c, sigma, f, subsidy=0):
    A, c, sigma, f, subsidy = map(Fraction, (A, c, sigma, f, subsidy))
    if not 0 <= subsidy <= f:
        raise ValueError("Se requiere 0 <= subsidio <= costo fijo real.")
    decision = optimum(A, c, sigma, f - subsidy)
    foreign_cs = decision["r"] / (sigma - 1)
    fiscal = -subsidy if decision["active"] else Fraction(0)
    exporter_plus_fiscal = decision["profit"] + fiscal
    efficient_variable = A * c ** (1 - sigma) / (sigma - 1)
    return {
        "private_profit": decision["profit"],
        "fiscal": fiscal,
        "exporter_plus_fiscal": exporter_plus_fiscal,
        "foreign_cs": foreign_cs,
        "partial_international": exporter_plus_fiscal + foreign_cs,
        "efficient_q": A * c ** (-sigma),
        "efficient_variable_surplus": efficient_variable,
        "efficient_active": efficient_variable > f,
        "active": decision["active"],
    }


def _selection_example():
    costs = [Fraction(2, 5), 1, 1, 1, 1, 1]
    return aggregate(16, costs, 2, 6), aggregate(16, costs, 2, 3)


def information_project():
    before, after = _selection_example()
    initial_sponsor = before["decisions"][0]
    sponsor, *followers = after["decisions"]
    g = sponsor["profit"] - initial_sponsor["profit"]
    B = sum(decision["profit"] for decision in followers)
    K = Fraction(6)
    payment = Fraction(7, 10)
    received = len(followers) * payment
    sponsor_net = g - K + received
    follower_net = followers[0]["profit"] - payment
    collective_net = g + B - K
    # Con sigma = 2, el excedente del comprador es igual al ingreso.
    foreign_increment = after["X"] - before["X"]
    return {
        "g": g,
        "B": B,
        "K": K,
        "private_net": g - K,
        "collective_net": collective_net,
        "foreign_cs_increment": foreign_increment,
        "international_increment": collective_net + foreign_increment,
        "payment_each": payment,
        "sponsor_after_transfer": sponsor_net,
        "follower_after_transfer": follower_net,
        "budget_balance": sponsor_net + len(followers) * follower_net - collective_net,
    }


def all_examples():
    before, after = _selection_example()
    return {
        "concentration": concentration_example("A") + concentration_example("B"),
        "subsidy": welfare(16, 1, 2, 6, 3),
        "real_saving": welfare(16, 1, 2, 3),
        "information": information_project(),
        "selection_before": before,
        "selection_after": after,
        "joint_change": adoption(16, 1, 2, 3, 3, 2, 1),
        "adoption_productive": adoption(16, Fraction(2, 5), 2, 3, 2, 1, 5),
        "adoption_less_productive": adoption(16, 1, 2, 3, 2, 1, 5),
    }


def json_ready(value):
    if isinstance(value, Fraction):
        return {"fraction": str(value), "value": float(value)}
    if isinstance(value, dict):
        return {key: json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_ready(item) for item in value]
    if isinstance(value, bool):
        return value
    if isinstance(value, Integral):
        return int(value)
    if isinstance(value, Real):
        return float(value) if isfinite(value) else None
    return value
