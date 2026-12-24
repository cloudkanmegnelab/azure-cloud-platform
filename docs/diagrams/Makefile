# ktayl IS architecture diagrams (diagrams-as-code — mingrammer + Graphviz)
# System dep: graphviz (`brew install graphviz` / `apt-get install -y graphviz`).
OUT := ../../website/static/img/architecture

.PHONY: setup generate check
setup:
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt

generate:
	.venv/bin/python ktayl_is_container.py
	.venv/bin/python embed_svg.py $(OUT)/ktayl_is_container.svg
	@echo "leaks:" && grep -c '/Users/' $(OUT)/ktayl_is_container.svg || true

# local same-environment drift check (Graphviz output isn't byte-identical across dot versions)
check: generate
	@git --no-pager diff --stat $(OUT) || true
