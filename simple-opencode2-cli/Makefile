CONTAINER_ENGINE ?= podman
export CONTAINER_ENGINE

.PHONY: build test test-image

build:
	$(CONTAINER_ENGINE) build --pull -t simple-opencode2-cli:latest .

test:
	python3 -m unittest discover -s pybadge/tests -v
	python3 -c 'import ast, pathlib; [ast.parse(p.read_text(), filename=str(p)) for p in pathlib.Path("pybadge/example").glob("*.py")]'
	sh -n pybadge/pybadge-photo

test-image:
	./build-test.sh
