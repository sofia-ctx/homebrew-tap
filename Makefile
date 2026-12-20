.DEFAULT_GOAL := verify
.PHONY: check test verify

check: test
	ruff check scripts tests
	ruff format --check scripts tests

test:
	python3 -B -m unittest discover -s tests

verify: check
	python3 scripts/check-cask.py
