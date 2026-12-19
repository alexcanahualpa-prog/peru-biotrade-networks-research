"""Gráficos del modelo y de los flujos aduaneros."""

from matplotlib import rc_context
from matplotlib.figure import Figure
import numpy as np

from .config import CARMIN, CORE, PRODUCTS, ROOT
from .model import concentration_example

DEMAND = 200
ELASTICITY = 3

STYLE = {
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 130,
    "savefig.dpi": 180,
    "axes.titleweight": "bold",
}


def _optimum():
    figure = Figure(figsize=(8, 4.4))
    axis = figure.subplots()
    cost = 2
    price = ELASTICITY / (ELASTICITY - 1) * cost
    private_quantity = DEMAND / price**ELASTICITY
    efficient_quantity = DEMAND / cost**ELASTICITY
    quantities = np.linspace(1, 28, 500)
    demand = (DEMAND / quantities) ** (1 / ELASTICITY)
    marginal_revenue = (1 - 1 / ELASTICITY) * demand
    axis.plot(quantities, demand, label="Demanda inversa")
    axis.plot(quantities, marginal_revenue, label="Ingreso marginal")
    axis.axhline(cost, color="black", label="Costo marginal")
    for fixed_cost, style in ((6, "--"), (3, ":")):
        axis.plot(quantities, cost + fixed_cost / quantities, style, label=f"CMe, f={fixed_cost}")
    gap = np.linspace(private_quantity, efficient_quantity, 200)
    axis.fill_between(gap, cost, (DEMAND / gap) ** (1 / ELASTICITY),
                      alpha=0.2, label="Pérdida intensiva")
    axis.scatter([private_quantity, efficient_quantity], [price, cost], color="black")
    axis.annotate("M privado", (private_quantity, price), xytext=(private_quantity + 1, price + 0.2))
    axis.annotate("E parcial", (efficient_quantity, cost), xytext=(efficient_quantity - 6, cost + 0.3))
    axis.set(
        xlim=(0, 28), ylim=(1, 5), xlabel="Cantidad ilustrativa",
        ylabel="Precio o costo (UM)", title="Menor costo fijo y elección condicional",
    )
    axis.legend(fontsize=8, ncol=2)
    return figure


def _information():
    figure = Figure(figsize=(7, 3))
    axis = figure.subplots()
    axis.barh(["Decisión individual", "Saldo colectivo"], [3, 3], label="g = 3")
    axis.barh(["Saldo colectivo"], [5], left=[3], label="B = 5")
    axis.axvline(6, color="black", linestyle="--", label="K = 6")
    axis.set(xlabel="UM ilustrativas", title="Incentivos para producir información")
    axis.legend()
    return figure


def _annual_basket(metrics):
    """Figura 3 del manuscrito: trayectoria anual del núcleo, no del comparador."""
    figure = Figure(figsize=(10, 4), layout="constrained")
    reach, concentration = figure.subplots(1, 2)
    reach.plot(metrics.year, metrics.destinations, marker="o", color="#186b70")
    concentration.plot(metrics.year, metrics.hhi, marker="o", color="#315a7b")
    reach.set(title="Destinos identificados", xlabel="Año", ylabel="Número de destinos")
    concentration.set(title="Concentración de ventas", xlabel="Año", ylabel="HHI (escala 0–1)")
    for axis in (reach, concentration):
        axis.set_xticks(metrics.year)
        axis.grid(axis="y", alpha=0.25)
    for x, y in zip(metrics.year, metrics.destinations):
        reach.annotate(str(y), (x, y), xytext=(0, 7), textcoords="offset points", ha="center")
    for x, y in zip(metrics.year.iloc[[0, -1]],
                    metrics.hhi.iloc[[0, -1]]):
        concentration.annotate(f"{y:.4f}", (x, y), xytext=(0, 7), textcoords="offset points", ha="center")
    reach.margins(y=.2)
    concentration.margins(y=.2)
    return figure


def _markets(metrics):
    figure = Figure(figsize=(11, 4.7))
    reach, concentration = figure.subplots(1, 2, sharey=True)
    codes = list(PRODUCTS)
    position = np.arange(len(codes))
    height = 0.35
    for year, shift, color in ((2020, -height / 2, "#38799a"), (2024, height / 2, "#e3a440")):
        annual = metrics.loc[metrics.year.eq(year)].set_index("hs10").loc[codes]
        reach.barh(position + shift, annual.destinations, height=height, label=str(year), color=color)
        concentration.barh(position + shift, annual.hhi, height=height, color=color)
    reach.set_yticks(position, [PRODUCTS[code] for code in codes])
    reach.invert_yaxis()
    reach.set_xlabel("Destinos")
    concentration.set_xlabel("HHI")
    reach.legend()
    figure.suptitle("Alcance y concentración por presentación")
    return figure


def _concentration_examples():
    figure = Figure(figsize=(10, 4))
    axes = figure.subplots(1, 2)
    for axis, case in zip(axes, ("A", "B"), strict=True):
        before, after = concentration_example(case)
        for stage, shift, label in ((before, -0.18, "Antes"), (after, 0.18, "Después")):
            axis.bar(np.arange(3) + shift, list(map(float, stage["values"])), width=0.35, label=label)
        axis.set_xticks(range(3), ["Principal", "Destino 2", "Destino 3"])
        axis.set_ylabel("Ingreso ilustrativo")
        axis.set_title(f"Caso {case}: HHI {float(before['hhi']):.4f} → {float(after['hhi']):.4f}")
        axis.legend()
    return figure


def _entry_threshold():
    figure = Figure(figsize=(7, 3.8))
    axis = figure.subplots()
    costs = np.linspace(1.5, 5, 300)
    mu = ELASTICITY / (ELASTICITY - 1)
    variable_profit = DEMAND * (mu * costs) ** (1 - ELASTICITY) / ELASTICITY
    axis.plot(costs, variable_profit, label="V(c)")
    for fixed_cost in (6, 3):
        threshold = (DEMAND / (ELASTICITY * fixed_cost)) ** (1 / (ELASTICITY - 1)) / mu
        axis.axhline(fixed_cost, linestyle="--", label=f"f={fixed_cost}")
        axis.axvline(threshold, linestyle=":", color="gray")
    axis.set(
        xlabel="Costo marginal (UM/unidad)", ylabel="Beneficio variable (UM)",
        title="Umbral de participación",
    )
    axis.legend()
    return figure


def _china_basket(quantities, metrics):
    figure = Figure(figsize=(10, 4))
    value_axis, share_axis = figure.subplots(1, 2)
    bilateral = quantities.loc[quantities.hs10.isin(CORE) & quantities.scope.eq("china")]
    values = (
        bilateral.pivot(index="year", columns="hs10", values="fob_usd")
        .reindex(columns=CORE)
        .fillna(0) / 1e6
    )
    value_axis.stackplot(values.index, *(values[code] for code in CORE),
                         labels=[PRODUCTS[code] for code in CORE])
    value_axis.set(xlabel="Año", ylabel="US$ millones", title="FOB a China")
    value_axis.legend(fontsize=7, loc="upper left")
    share_axis.plot(metrics.year, 100 * metrics.china_share, marker="o")
    share_axis.set(xlabel="Año", ylabel="Porcentaje", title="Cuota de China en la canasta")
    return figure


def _carmine_indices(quantities):
    figure = Figure(figsize=(10, 3.8))
    weight_axis, unit_value_axis = figure.subplots(1, 2)
    carmine = quantities.loc[quantities.hs10.eq(CARMIN)]
    for scope, label in (("china", "China"), ("other", "Otros destinos")):
        series = carmine.loc[carmine.scope.eq(scope)].sort_values("year")
        weight_axis.plot(series.year, 100 * series.net_kg / series.net_kg.iloc[0],
                         marker="o", label=label)
        unit_value_axis.plot(series.year, 100 * series.unit_value / series.unit_value.iloc[0],
                             marker="o", label=label)
    for axis, title in ((weight_axis, "Peso neto"), (unit_value_axis, "Valor por kg")):
        axis.set(xlabel="Año", ylabel="Índice 2020 = 100", title=title)
        axis.legend()
    return figure


def generate(results, root=ROOT):
    folder = root / "outputs/figures"
    folder.mkdir(parents=True, exist_ok=True)
    with rc_context(STYLE):
        figures = {
            "fig01_optimo_bienestar": _optimum(),
            "fig02_umbral": _entry_threshold(),
            "fig03_grado_hhi": _annual_basket(results["core_metrics"]),
            "fig_productos_grado_hhi": _markets(results["product_metrics"]),
            "fig04_contraejemplos": _concentration_examples(),
            "fig05_informacion": _information(),
            "fig06_china": _china_basket(results["quantities"], results["core_metrics"]),
            "fig07_colorantes": _carmine_indices(results["quantities"]),
        }
        for name, figure in figures.items():
            for extension in ("png", "svg"):
                figure.savefig(folder / f"{name}.{extension}", bbox_inches="tight")
