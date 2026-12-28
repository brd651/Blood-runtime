# Paths may be set in the environment or on the make command line.
BLOOD ?= blood
BLOOD_CC ?= clang
BLOOD_TOOLCHAIN := 0.0.25
BLOOD_OFFLINE ?= 1
BLOOD_JOBS ?= 2
PYTHON ?= python3
export BLOOD BLOOD_CC BLOOD_OFFLINE BLOOD_JOBS BLOOD_TOOLCHAIN
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: check test memory mmsg examples host verify smoke package api qualify soak production
check test memory mmsg examples host verify smoke:
	$(PYTHON) tests/verify.py $@

.PHONY: lint
lint:
	"$(BLOOD)" lint

.PHONY: fetch
fetch:
	BLOOD_OFFLINE=0 "$(BLOOD)" pkg fetch

api:
	$(PYTHON) tests/api.py

qualify: verify
	$(PYTHON) tests/qualify.py

package: qualify
	$(PYTHON) tools/package.py

# Each mode runs in one process for the requested duration.
soak: export BRT_SOAK_SECONDS ?= 600
soak: qualify

# Require measured cross-node access and interleaved placement.
production: export BRT_SOAK_SECONDS ?= 3600
production: override export BRT_REQUIRE_MULTI = 1
production: qualify
