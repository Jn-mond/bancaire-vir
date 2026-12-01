# BANCAIRE-VIR - construction et tests (Linux, WSL ou conteneur Docker)
#
#   make            compile tout
#   make test       tests unitaires COBOL, tests de propriétés, Gherkin
#   make trace      matrice règles <-> tests (échoue si une règle livrée n'a pas de test)
#   make ci         tout ce que lance l'intégration continue

COBC      ?= cobc
# Dialecte IBM strict : refuse les extensions non portables vers z/OS.
# -Wall : tous les avertissements. Un avertissement COBOL (fichier .cbl ou
# .cpy) fait échouer la construction ; les messages du compilateur C
# sous-jacent sont affichés sans bloquer.
COBFLAGS  ?= -std=ibm-strict -Wall -I src/copy
BUILD     := build
MODULES   := $(BUILD)/VIRIBAN.so
TESTPGMS  := $(BUILD)/VIRIBUT $(BUILD)/VIRIBTD

export COB_LIBRARY_PATH := $(CURDIR)/$(BUILD)

# Un fichier produit par une règle en échec est supprimé.
.DELETE_ON_ERROR:

.PHONY: all test test-cobol test-prop test-gherkin trace ci clean table-iban

all: $(MODULES) $(TESTPGMS)

$(BUILD):
	mkdir -p $(BUILD)

# Sous-programmes : modules chargeables, comme une load library z/OS.
$(BUILD)/%.so: src/cobol/%.cbl src/copy/*.cpy | $(BUILD)
	$(COBC) -m $(COBFLAGS) -o $@ $< 2> $(BUILD)/$*.log; status=$$?; \
	cat $(BUILD)/$*.log; \
	if [ $$status -ne 0 ] || grep -Eq "^(src|tests)/.*: (warning|error)" $(BUILD)/$*.log; then echo "Compilation $* : erreur ou avertissement COBOL"; exit 1; fi

# Programmes de test : exécutables autonomes.
$(BUILD)/%: tests/cobol/%.cbl src/copy/*.cpy | $(BUILD)
	$(COBC) -x $(COBFLAGS) -o $@ $< 2> $(BUILD)/$*.log; status=$$?; \
	cat $(BUILD)/$*.log; \
	if [ $$status -ne 0 ] || grep -Eq "^(src|tests)/.*: (warning|error)" $(BUILD)/$*.log; then echo "Compilation $* : erreur ou avertissement COBOL"; exit 1; fi

test: test-cobol test-prop test-gherkin

test-cobol: all
	$(BUILD)/VIRIBUT

test-prop: all
	python3 -m pytest -q tests/python

test-gherkin: all
	cd specs && python3 -m behave --format progress --no-capture

trace:
	python3 tools/tracabilite.py

ci: test trace

# Régénère la table des formats IBAN à partir du registre (voir l'en-tête du script).
table-iban:
	python3 tools/gen_table_iban.py > src/copy/VIRIBTB.cpy

clean:
	rm -rf $(BUILD)
