# BANCAIRE-VIR - construction et tests (Linux, WSL ou conteneur Docker)
#
#   make            compile tout
#   make test       tests unitaires COBOL, tests de propriétés, Gherkin
#   make lint       contrôle de style et de qualité du code Python (ruff)
#   make trace      matrice règles <-> tests (échoue si une règle livrée n'a pas de test)
#   make ci         tout ce que lance l'intégration continue

COBC      ?= cobc
# Dialecte IBM strict : refuse les extensions non portables vers z/OS.
# -Wall : tous les avertissements. Un avertissement COBOL (fichier .cbl ou
# .cpy) fait échouer la construction ; les messages du compilateur C
# sous-jacent sont affichés sans bloquer.
# -debug : contrôles à l'exécution (indices, références partielles, données
# non numériques), comme SSRANGE et NUMCHECK sur z/OS.
COBFLAGS  ?= -std=ibm-strict -Wall -debug -I src/copy
BUILD     := build
# Tout source de src/cobol est un sous-programme ; tout source de
# tests/cobol est un test unitaire (préfixe UT) ou un pilote (préfixe PG).
MODULES   := $(patsubst src/cobol/%.cbl,$(BUILD)/%.so,$(wildcard src/cobol/*.cbl))
TESTPGMS  := $(patsubst tests/cobol/%.cbl,$(BUILD)/%,$(wildcard tests/cobol/*.cbl))
UTPGMS    := $(filter $(BUILD)/UT%,$(TESTPGMS))
# Tout source de src/batch est un programme principal de la chaîne
# (un step du JCL VIRJ0100).
BATCH     := $(patsubst src/batch/%.cbl,$(BUILD)/%,$(wildcard src/batch/*.cbl))

export COB_LIBRARY_PATH := $(CURDIR)/$(BUILD)

# Un fichier produit par une règle en échec est supprimé.
.DELETE_ON_ERROR:

.PHONY: all lint test test-cobol test-prop test-gherkin trace ci clean table-iban copybooks remise-demo chaine-demo

all: $(MODULES) $(TESTPGMS) $(BATCH)

$(BUILD):
	mkdir -p $(BUILD)

# Sous-programmes : modules chargeables, comme une load library z/OS.
$(BUILD)/%.so: src/cobol/%.cbl src/copy/*.cpy | $(BUILD)
	@echo "cobc -m $<"; $(COBC) -m $(COBFLAGS) -o $@ $< 2> $(BUILD)/$*.log; status=$$?; \
	cat $(BUILD)/$*.log; \
	if [ $$status -ne 0 ] || grep -Eq "^(src|tests)/.*: (warning|error)" $(BUILD)/$*.log; then echo "Compilation $* : erreur ou avertissement COBOL"; exit 1; fi

# Programmes de test : exécutables autonomes.
$(BUILD)/%: tests/cobol/%.cbl src/copy/*.cpy | $(BUILD)
	@echo "cobc -x $<"; $(COBC) -x $(COBFLAGS) -o $@ $< 2> $(BUILD)/$*.log; status=$$?; \
	cat $(BUILD)/$*.log; \
	if [ $$status -ne 0 ] || grep -Eq "^(src|tests)/.*: (warning|error)" $(BUILD)/$*.log; then echo "Compilation $* : erreur ou avertissement COBOL"; exit 1; fi

# Programmes de la chaîne : exécutables autonomes qui appellent les modules.
$(BUILD)/%: src/batch/%.cbl src/copy/*.cpy | $(BUILD)
	@echo "cobc -x $<"; $(COBC) -x $(COBFLAGS) -o $@ $< 2> $(BUILD)/$*.log; status=$$?; \
	cat $(BUILD)/$*.log; \
	if [ $$status -ne 0 ] || grep -Eq "^(src|tests)/.*: (warning|error)" $(BUILD)/$*.log; then echo "Compilation $* : erreur ou avertissement COBOL"; exit 1; fi

test: test-cobol test-prop test-gherkin

test-cobol: all
	@echec=0; for p in $(UTPGMS); do $$p || echec=1; done; exit $$echec

test-prop: all
	python3 -m pytest -q tests/python

test-gherkin: all
	cd specs && python3 -m behave --format progress --no-capture

lint:
	python3 -m ruff check src tools tests specs

trace:
	python3 tools/tracabilite.py

ci: lint test trace

# Régénère la table des formats IBAN à partir du registre (voir l'en-tête du script).
table-iban:
	python3 tools/gen_table_iban.py > src/copy/CPVIRIBT.cpy

# Régénère les copybooks d'enregistrements à partir de leur définition Python.
copybooks:
	PYTHONPATH=src/python python3 -m virsepa.enregistrements src/copy

# Démonstration du lot 2 : génère une remise, puis la convertit.
remise-demo: | $(BUILD)
	PYTHONPATH=src/python python3 -m virsepa.generateur --lots 3 --tx 20 --graine 1 $(BUILD)/remise.xml
	PYTHONPATH=src/python python3 -m virsepa.remise --xsd schemas/EPC132-08_2025_V1.0_pain.001.001.09.xsd \
	    $(BUILD)/remise.xml $(BUILD)/VIRTRN.dat $(BUILD)/VIRREJ.dat $(BUILD)/VIRRCU.dat

# Démonstration du lot 3 : une remise de 60 virements traitée du 02/12 au 07/12/2026.
chaine-demo: all
	PYTHONPATH=src/python python3 -m virsepa.chaine $(BUILD)/demo

clean:
	rm -rf $(BUILD)
