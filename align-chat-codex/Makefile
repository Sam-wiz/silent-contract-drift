.PHONY: test audit matrix

test:
	python3 -m unittest discover -s tests -v

audit:
	python3 scripts/audit_pilot.py evidence/gpt55-validation /tmp/driftlab-audit-$$(date +%s).json

matrix:
	python3 scripts/validate_matrix.py /tmp/driftlab-matrix-$$(date +%s).json
