# Shortcuts for the data pipeline, notebooks and tests. `make help` lists them.
.PHONY: help data notebooks test

help:  ## list the targets
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/:/'

data:  ## download the CFPB archive (1.4 GB) and convert it to Parquet (skips finished files)
	uv run python -m fintriage.data.download --dest data/raw
	uv run python -m fintriage.data.to_parquet --src data/raw --dest data/processed/complaints

notebooks:  ## run every notebook top to bottom and save its outputs
	uv run --group notebooks jupyter nbconvert --to notebook --execute --inplace \
		--ExecutePreprocessor.timeout=1800 notebooks/*.ipynb

test:  ## run the unit tests
	uv run pytest
