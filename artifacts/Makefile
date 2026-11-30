# Generate CTF artifacts into out/. Run from the repo root as `make artifacts`.
# All secrets and flags derive from the per-build seed in chain.yml (see derive.py).
PY   := python3
OUT  := out
CONF := chain.yml

.PHONY: all seed clean

seed:
	@$(PY) -c "import secrets; print('seed: \"%s\"' % secrets.token_hex(16))" > $(CONF)
	@echo "Wrote $(CONF) with a fresh per-build seed."

all: $(CONF) | $(OUT)
	$(PY) pcap/make_pcap.py         --config $(CONF) --out $(OUT)/sync.pcap
	$(PY) vault/make_vault.py       --config $(CONF) --out $(OUT)/secrets.bin
	$(PY) polyglot/make_polyglot.py --config $(CONF) --out $(OUT)/polyglot.gif
	$(PY) git/make_repo.py          --config $(CONF) --out $(OUT)/meridian-infra
	$(PY) make_flags.py             --config $(CONF) --out $(OUT)
	cp vault/unlock.py  $(OUT)/unlock.py

$(CONF):
	@echo "Missing chain.yml — run 'make artifacts' after 'make -C artifacts seed'," >&2
	@echo "or copy chain.example.yml to chain.yml and set a seed." >&2
	@exit 1

$(OUT):
	mkdir -p $(OUT)

clean:
	rm -rf $(OUT)
