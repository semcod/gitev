.PHONY: test build release-preview release
test:
	python -m unittest discover -s tests -v
build: test
	python -m build
	python -m twine check dist/*
release-preview: test
	goal push --dry-run
release: test
	goal push
