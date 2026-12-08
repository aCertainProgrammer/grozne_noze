include .env
export

ifeq ($(OS),Windows_NT)
PYTHON := py -3
IMPORTER_PYTHON := importer/.venv/Scripts/python.exe
else
PYTHON := python3
IMPORTER_PYTHON := importer/.venv/bin/python
endif

.PHONY: backup dump restore init import-setup import
backup:
	bash deploy/backup.sh $(if $(ARCHIVE),"$(ARCHIVE)")

dump: backup

restore:
	bash deploy/restore.sh "$(ARCHIVE)"

init:
	bash deploy/init.sh

$(IMPORTER_PYTHON):
	$(PYTHON) -m venv importer/.venv
	$(IMPORTER_PYTHON) -m pip install -r importer/requirements.txt

import-setup:
	$(PYTHON) -m venv importer/.venv
	$(IMPORTER_PYTHON) -m pip install -r importer/requirements.txt

import: $(IMPORTER_PYTHON)
	$(IMPORTER_PYTHON) importer/main.py
