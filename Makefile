PYTHON ?= python3
CFLAGS := -std=c11 -O3 -Wall -Wextra -Werror -pedantic
export CUDA_VISIBLE_DEVICES :=
export WEIGHTS := 0
export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export MKL_NUM_THREADS := 1

.PHONY: check test sweep

check: test sweep

test:
	@set -eu; for flags in "-I -B" "-I -O -B" "-I -B -W error"; do \
	    echo "Testing $$flags"; \
	    $(PYTHON) $$flags -m unittest discover -s tests; \
	    $(PYTHON) $$flags -m unittest discover -s studies/volkersen-anchor-audit; \
	done
	@set -eu; tmp=$$(mktemp -d); trap 'rm -f "$$tmp/stock" "$$tmp/sanitized"; rmdir "$$tmp"' EXIT; \
	$(CC) $(CFLAGS) stock.c tests/test_stock.c -o "$$tmp/stock"; \
	"$$tmp/stock"; \
	$(CC) $(CFLAGS) -g -fno-omit-frame-pointer -fsanitize=address,undefined \
	    -fno-sanitize-recover=all stock.c tests/test_stock.c -o "$$tmp/sanitized"; \
	"$$tmp/sanitized"

sweep:
	$(PYTHON) -I -B -W error truss_sweep.py
	@set -eu; tmp=$$(mktemp -d); trap 'rm -f "$$tmp/stock.so"; rmdir "$$tmp"' EXIT; \
	$(CC) $(CFLAGS) -fPIC -shared stock.c -o "$$tmp/stock.so"; \
	$(PYTHON) -I -B -W error manufacturing_sweep.py "$$tmp/stock.so"
