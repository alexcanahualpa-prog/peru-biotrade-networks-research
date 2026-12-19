# Peru Biotrade Networks

Research code on export-market reach, geographical concentration, and firm-level mechanisms of market access. The empirical application covers five Peruvian HS10 product categories associated with potential biotrade (2020–2024); fresh grapes are a descriptive benchmark. The framework combines an illustrative partial-equilibrium model and weighted product–destination networks.

**Status:** research project with an audited computational implementation; not a peer-reviewed publication or a causal estimate. Original third-party datasets are not distributed in this repository.

## Run in Jupyter Notebook

From the project root (Python 3.10+):

```bash
python -m pip install -r requirements.txt
python -m notebook Demo.ipynb
```

Restart the kernel and run all cells in **Demo.ipynb** to explore the model and network metrics with synthetic data. No external dataset is needed.

For the full empirical analysis, obtain the authorized inputs as documented in [data/README.md](data/README.md), then open `Biocomercio.ipynb`. It reconstructs the trade flows, generates tables and figures, and evaluates sensitivity scenarios.

## Project structure

- `Biocomercio.ipynb`: reproducible empirical and theoretical analysis.
- `Demo.ipynb`: illustrative model and fictional network.
- `biocomercio/`: ingestion, validation, economic model, network metrics, plotting, independent audit.
- `data/`: source manifest, acquisition and schema notes; original data only in the private distribution.
- `docs/`: [methods](docs/METODO.md), [sources](docs/FUENTES.md), [research-output map](docs/MAPA_ARTICULO.md).
- `tests/`: mathematical and computational tests.
- `outputs/` and `data/processed/`: regenerated locally; ignored by Git.

## Verify and test

```bash
python -m biocomercio.verify_snapshot
python -m unittest discover -s tests -v
```

The first command verifies the original snapshot (it reports missing inputs in the data-free distribution). See [data instructions](data/README.md) for acquisition and exact provenance. The data-free distribution includes only tests that do not require the original snapshot.

## Interpretation and reuse

Market expansion and changes in concentration are descriptive, conditional on the selected product basket and geographic rules. Unit values are not firm-specific prices; no certification effect is identified. The project does not license redistribution of source records. Third-party data remain subject to their respective providers’ terms.
