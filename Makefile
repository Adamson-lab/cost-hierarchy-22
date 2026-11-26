PY=PYTHONPATH=src python3
.PHONY: data validate report diagram test all
data:      ; python3 scripts/gen_sample.py
validate:  ; $(PY) -m costhier validate
report:    ; $(PY) -m costhier allocate --out docs/showback-report.md
diagram:   ; $(PY) -m costhier render --out docs/live-hierarchy.mmd
test:      ; $(PY) -m unittest discover -s tests -v
all: data validate report diagram test
