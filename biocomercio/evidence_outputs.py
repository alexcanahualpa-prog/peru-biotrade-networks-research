"""Exportación de tablas y del contraste de valor y peso."""

import json

from .config import CHINA, CORE, PRODUCTS, YEARS
from .evidence import FIRM_SERIES, YEARS_COMPARED

TEX_TABLES = ("evidencia_macros.tex", "tabla_K1.tex", "tabla_M1.tex")
TEX_FIGURE = "fig_6_contraste_china.pdf"
FIRM_FIGURE = "fig_firmas_mundo"
DESTINATION_FIGURE = "fig_destinos_mundo"


def number(value, places=2):
    return format(value, f",.{places}f").replace(",", r"\,").replace(".", ",")


def write_tex_macros(evidence, destination):
    facts = evidence["facts"].set_index("fact_id").valor
    summary = evidence["summary"]
    changes = evidence["changes"].set_index("series")
    values = {
        "Ecokg": (facts["ecoparaiso_kg"], 0),
        "EcoFOB": (facts["ecoparaiso_fob"], 0),
        "EcoCuota": (summary["ecoparaiso_share_tara_china_2024_pct"], 2),
        "BioInicial": (facts["bioextractos_2021"], 0),
        "BioEntrada": (facts["bioextractos_2022"], 2),
        "BioFinal": (facts["bioextractos_2024"], 2),
        "Tarifa": (facts["tarifa_cu"], 0),
        "Umbral": (summary["tariff_example_revenue_break_even_usd"], 0),
        "NuevasChina": (facts["mincetur_total"], 0),
        "NuevasAgro": (facts["mincetur_agro"], 0),
        "TaraCuota": (summary["tara_share_basket_china_2024_pct"], 1),
        "TaraCrecimiento": (summary["tara_share_bilateral_basket_growth_2020_2024_pct"], 1),
        "EspejoValor": (changes.at["espejo_peru", "value_change_pct"], 2),
        "EspejoPesoCae": (-changes.at["espejo_peru", "weight_change_pct"], 2),
        "OtrosValor": (changes.at["carmin_otros", "value_change_pct"], 2),
        "OtrosPesoCae": (-changes.at["carmin_otros", "weight_change_pct"], 2),
        "SolubleInicial": (facts["carmin_soluble_2023"], 2),
        "SolubleFinal": (facts["carmin_soluble_2024"], 2),
        "LiquidoInicial": (facts["carmin_liquido_2023"], 2),
        "LiquidoFinal": (facts["carmin_liquido_2024"], 2),
        "CRtres": (summary["cr3_carmine_2021_pct"], 2),
        "AcopioInicial": (facts["apt_acopio_2008"], 0),
        "AcopioFinal": (facts["apt_acopio_2012"], 0),
        "Asociaciones": (facts["pbd_asociaciones"], 0),
        "MargenInicial": (facts["pbd_margen_2010"], 2),
        "MargenFinal": (facts["pbd_margen_2012"], 2),
        "Beneficiarios": (facts["sse_beneficiarios"], 0),
        "Barron": (facts["barron_sacio_18"], 0),
        "SchusterFirmas": (facts["schuster_firmas"], 0),
        "BoonaertPrecio": (facts["boonaert_precio"], 0),
        "BoonaertRinde": (facts["boonaert_rendimiento"], 0),
        "TaraActivasAntes": (facts["tara_activas_2023"], 0),
        "TaraActivasFin": (facts["tara_activas_2024"], 0),
        "MacaActivasAntes": (facts["maca_activas_2022"], 0),
        "MacaActivasFin": (facts["maca_activas_2023"], 0),
        "CostoControlAPT": (summary["sierra_norte_sic_spent_pen"], 0),
        "AporteAPT": (summary["sierra_norte_apt_contribution_pen"], 0),
        "EjecucionCajamarca": (facts["cajamarca_procompite_total"], 2),
        "ContrapartidaCoop": (facts["cajamarca_procompite_coop"], 0),
    }
    lines = []
    for key, (value, places) in values.items():
        lines.append(r"\newcommand{\Emp" + key + "}{" + number(value, places) + "}")
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_table(columns, header, rows, destination):
    lines = [
        r"\begin{tabularx}{\linewidth}{" + columns + "}",
        r"\toprule", " & ".join(header) + r" \\", r"\midrule",
        *(" & ".join(row) + r" \\" for row in rows),
        r"\bottomrule", r"\end{tabularx}",
    ]
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_tex_tables(evidence, destination):
    names = {
        "carmin_china": "Carmín a China",
        "carmin_otros": "Carmín a los demás destinos",
        "tara_china": "Tara en polvo a China",
        "espejo_peru": "China desde Perú (HS6)",
        "espejo_mundo": "China desde el mundo (HS6)",
    }
    rows = []
    for key, label in names.items():
        annual = evidence["levels"][evidence["levels"].series.eq(key)].set_index("year")
        row = [label]
        for field, scale in (("value_usd", 1e6), ("net_kg", 1000), ("usd_per_kg", 1)):
            row.append(" / ".join(number(annual.at[year, field] / scale) for year in YEARS_COMPARED))
        rows.append(row)
    write_table(
        r"@{}l*{3}{>{\raggedleft\arraybackslash}X}@{}",
        ("Serie", r"Valor (millones US\$)", "Peso (t)", r"Valor por kg (US\$)"),
        rows, destination / "tabla_K1.tex",
    )
    rows = []
    for m in evidence["markets"].itertuples():
        rows.append([
            m.product, number(m.fob_2024_usd / 1e6),
            f"{m.markets_2020} / {m.markets_2024}",
            f"{number(m.hhi_2020, 3)} / {number(m.hhi_2024, 3)}",
            m.main_markets_2024,
        ])
    write_table(
        r"@{}lrrr>{\raggedright\arraybackslash}X@{}",
        ("Producto", r"\shortstack{FOB 2024\\(millones US\$)}",
         r"\shortstack{Destinos\\2020 / 2024}", r"\shortstack{HHI\\2020 / 2024}",
         "Principales destinos en 2024"),
        rows, destination / "tabla_M1.tex",
    )
    write_tex_macros(evidence, destination / "evidencia_macros.tex")


def plot_changes(changes, pdf, png):
    from matplotlib import rc_context
    from matplotlib.figure import Figure
    from matplotlib.ticker import FuncFormatter, MultipleLocator

    series = ("carmin_china", "carmin_otros", "espejo_peru", "tara_china")
    labels = ("Carmín a China (HS10)", "Carmín a los demás destinos (HS10)",
              "China importa de Perú (HS6)", "Tara en polvo a China (HS10)")
    data = changes.set_index("series").loc[list(series)]
    with rc_context({"font.family": "DejaVu Sans", "font.size": 10}):
        fig = Figure(figsize=(8, 2.6))
        ax = fig.subplots()
        fig.subplots_adjust(left=0.36, right=0.975, top=0.77, bottom=0.16)
        for field, legend, color, offset in (
            ("value_change_pct", "Valor en US$", "#006862", -0.17),
            ("weight_change_pct", "Peso neto", "#834713", 0.17),
        ):
            values = data[field].to_list()
            bars = ax.barh([i + offset for i in range(len(series))], values, height=0.27,
                           color=color, label=legend, zorder=3)
            for bar, val in zip(bars, values, strict=True):
                label = f"{val:+.1f} %".replace(".", ",").replace("-", "−")
                ax.annotate(label, (val, bar.get_y() + bar.get_height() / 2),
                            xytext=(4 if val >= 0 else -4, 0), textcoords="offset points",
                            ha="left" if val >= 0 else "right", va="center",
                            color=color, fontsize=9, fontweight="bold")
        ax.set_yticks(range(len(series)), labels, fontsize=9)
        ax.set_xlim(-54, 43)
        ax.invert_yaxis()
        ax.xaxis.set_major_locator(MultipleLocator(20))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x)} %".replace("-", "−")))
        ax.xaxis.grid(True, color="#DFE5EA", linewidth=0.8, zorder=0)
        ax.axvline(0, color="#536470", lw=0.9)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0, labelcolor="#263949")
        ax.tick_params(axis="y", pad=8)
        ax.legend(loc="lower center", bbox_to_anchor=(0.50, 1.03), ncol=2, frameon=False, fontsize=9)
        fig.savefig(pdf, metadata={"CreationDate": None, "ModDate": None})
        fig.savefig(png, dpi=220)


def plot_firm_entries(entries):
    from matplotlib.figure import Figure

    figure = Figure(figsize=(8.8, 2.55), layout="constrained")
    axes = figure.subplots(1, 2, sharey=True)
    for axis, (source_id, title), color in zip(
        axes, FIRM_SERIES.items(), ("#186b70", "#315a7b"), strict=True,
    ):
        annual = entries.loc[entries.source_id.eq(source_id)].set_index("year")
        counts = annual.first_observed.reindex(YEARS)
        observed = counts.dropna()
        bars = axis.bar(observed.index, observed.astype(int), width=0.58, color=color, zorder=3)
        axis.bar_label(bars, labels=[str(value) for value in observed], padding=3, fontsize=12)
        for year in counts.index[counts.isna()]:
            axis.text(year, 0.24, "—", color="#637885", ha="center", fontsize=13)
        axis.set_title(title, fontsize=12.5, loc="left", fontweight="bold")
        axis.set_xticks(YEARS)
        axis.set_ylim(0, 6.15)
        axis.set_yticks((0, 2, 4, 6))
        axis.set_xlabel("Año")
        axis.grid(axis="y", color="#dbe4ea", linewidth=0.75, zorder=0)
        axis.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Firmas")
    return figure


def plot_destinations(destinations):
    from matplotlib.figure import Figure
    from matplotlib.ticker import PercentFormatter

    figure = Figure(figsize=(9.4, 3.8), layout="constrained")
    axes = figure.subplots(2, 3, sharex=True).ravel()
    leading = {
        hs: destinations.loc[destinations.hs10.eq(hs)].nlargest(3, "share").sort_values("share")
        for hs in CORE
    }
    # La misma escala permite comparar concentración entre presentaciones.
    for axis, (hs, markets) in zip(axes, leading.items()):
        axis.barh(
            markets.destination, 100 * markets.share, height=0.63, zorder=3,
            color=markets.partner.map(lambda partner: "#b46b20" if partner == CHINA else "#186b70"),
        )
        for index, share in enumerate(markets.share):
            label = f"{100 * share:.1f} %".replace(".", ",")
            axis.text(100 * share + 1.3, index, label, va="center", fontsize=9)
        axis.set_title(PRODUCTS[hs], loc="left", fontsize=11.5, fontweight="bold")
        axis.tick_params(axis="x", labelbottom=True, labelsize=8)
        axis.tick_params(axis="y", labelsize=9, length=0)
        axis.set_xlim(0, 88)
        axis.set_xticks((0, 25, 50, 75))
        axis.xaxis.set_major_formatter(PercentFormatter())
        axis.grid(axis="x", color="#dbe4ea", linewidth=0.75, zorder=0)
        axis.spines[["top", "right", "left"]].set_visible(False)
    axes[-1].set_visible(False)
    return figure


def write(evidence, root, figures):
    tables = root / "outputs/tables"
    tex_tables = root / "outputs/latex/tablas"
    tex_figures = root / "outputs/latex/figuras"
    tables.mkdir(parents=True, exist_ok=True)
    tex_tables.mkdir(parents=True, exist_ok=True)
    for part in ("levels", "changes", "markets", "firm_entries", "destinations"):
        evidence[part].to_csv(tables / f"evidence_{part}.csv", index=False)
    (tables / "evidence_summary.json").write_text(
        json.dumps(evidence["summary"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    write_tex_tables(evidence, tex_tables)
    if figures:
        tex_figures.mkdir(parents=True, exist_ok=True)
        (root / "outputs/figures").mkdir(parents=True, exist_ok=True)
        plot_changes(evidence["changes"], tex_figures / TEX_FIGURE,
                     root / "outputs/figures/fig08_contraste_china.png")
        for name, figure in (
            (FIRM_FIGURE, plot_firm_entries(evidence["firm_entries"])),
            (DESTINATION_FIGURE, plot_destinations(evidence["destinations"])),
        ):
            figure.savefig(tex_figures / f"{name}.pdf", metadata={"CreationDate": None})
            figure.savefig(root / "outputs/figures" / f"{name}.png", dpi=200)


def sync_to_latex(root, project):
    """Copia las tablas y la figura al proyecto LaTeX."""
    if not (project / "articulo.tex").is_file():
        raise ValueError("Indica la carpeta que contiene articulo.tex.")
    tex_figures = (TEX_FIGURE, f"{FIRM_FIGURE}.pdf", f"{DESTINATION_FIGURE}.pdf")
    for folder, filenames in (("tablas", TEX_TABLES), ("figuras", tex_figures)):
        target_dir = project / folder
        target_dir.mkdir(exist_ok=True)
        for filename in filenames:
            source = root / "outputs/latex" / folder / filename
            (target_dir / filename).write_bytes(source.read_bytes())
