PY ?= python3

all: exposure coded allcause model report

gridmet:
	$(PY) scripts/fetch_gridmet.py
exposure: gridmet
	$(PY) scripts/build_state_week_temperature.py
coded:
	$(PY) scripts/fetch_wonder_coded.py
	$(PY) scripts/build_heat_coded_mortality.py
	$(PY) scripts/heat_coded_qc.py
nchs:
	$(PY) scripts/fetch_nchs_public_use.py
hierarchy: nchs coded
	$(PY) scripts/coding_hierarchy.py
allcause:
	$(PY) scripts/fetch_wonder_allcause.py
	$(PY) scripts/build_weekly_allcause.py
model: exposure allcause coded
	$(PY) scripts/fit_weekly_model.py
strata: model
	$(PY) scripts/fetch_wonder_strata.py
	$(PY) scripts/fit_strata.py
report: model strata hierarchy
	$(PY) scripts/capture_metrics.py
test:
	$(PY) -m pytest -q tests
public-tables: coded
	$(PY) scripts/make_public_tables.py
verify-ledgers:
	$(PY) scripts/verify_ledgers.py

# Part A: reproducible from committed processed data only (no WONDER access needed).
reproduce-public:
	rm -rf output/cache output/_released && mkdir -p output/_released
	cp -r output/tables output/qc output/_released/
	$(PY) scripts/fit_weekly_model.py --stop-after S4_harm4
	$(PY) scripts/fit_weekly_model.py
	$(PY) scripts/capture_metrics.py
	$(PY) scripts/check_gate_values.py output/_released

.PHONY: all gridmet exposure coded nchs hierarchy allcause model strata report test public-tables verify-ledgers reproduce-public
