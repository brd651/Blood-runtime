# Paths may be set in the environment or on the make command line.
BLOOD ?= blood
BLOOD_CC ?= clang
BLOOD_OFFLINE ?= 1
BLOOD_JOBS ?= 2
PYTHON ?= python3
export BLOOD BLOOD_CC BLOOD_OFFLINE BLOOD_JOBS
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: check test memory mmsg examples host verify legacy smoke package api qualify soak
check test memory mmsg examples host verify legacy smoke:
	$(PYTHON) tests/verify.py $@

api:
	$(PYTHON) tests/api.py

qualify: verify
	$(PYTHON) tests/qualify.py

package: qualify
	$(PYTHON) tools/package.py

# Each mode runs in one process for the requested duration.
soak: export BRT_SOAK_SECONDS ?= 600
soak: qualify
