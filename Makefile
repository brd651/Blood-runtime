# Paths may be set in the environment or on the make command line.
BLOOD ?= blood
BLOOD_CC ?= clang
BLOOD_OFFLINE ?= 1
BLOOD_JOBS ?= 2
PYTHON ?= python3
export BLOOD BLOOD_CC BLOOD_OFFLINE BLOOD_JOBS
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: check test memory mmsg examples host verify legacy smoke package
check test memory mmsg examples host verify legacy smoke:
	$(PYTHON) tests/verify.py $@

package: verify
	$(PYTHON) tools/package.py
