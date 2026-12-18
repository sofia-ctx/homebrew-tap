.DEFAULT_GOAL := verify
.PHONY: verify

verify:
	python3 scripts/check-cask.py
