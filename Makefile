include .env
export

ifeq ($(OS),Windows_NT)
PYTHON := py -3
IMPORTER_PYTHON := importer/.venv/Scripts/python.exe
TEST_PYTHON := tests/.venv/Scripts/python.exe
else
PYTHON := python3
IMPORTER_PYTHON := importer/.venv/bin/python
TEST_PYTHON := tests/.venv/bin/python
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

import-setup importer/.venv/.installed: importer/requirements.txt | $(IMPORTER_PYTHON)
	$(IMPORTER_PYTHON) -m pip install -r importer/requirements.txt
	$(IMPORTER_PYTHON) -c "from pathlib import Path; Path('importer/.venv/.installed').touch()"

import: importer/.venv/.installed
	$(IMPORTER_PYTHON) importer/main.py

BASE_URL ?= https://localhost/

ifeq ($(MAKECMDGOALS),test)
export E2E_RUN_DIR := artifacts/$(shell $(PYTHON) -c "from datetime import datetime; print(datetime.now().strftime('%Y%m%d-%H%M%S-%f'))")
endif

TEST_READY := tests/.venv/.playwright-ready

$(TEST_READY): tests/requirements.txt Makefile
	$(PYTHON) -m venv tests/.venv
	"$(TEST_PYTHON)" -m pip install -r tests/requirements.txt
	"$(TEST_PYTHON)" -m playwright install --with-deps chromium
	"$(TEST_PYTHON)" -c "from pathlib import Path; Path(r'$@').touch()"

.PHONY: test
test: $(TEST_READY)
	"$(TEST_PYTHON)" -m pytest tests/ --browser chromium --base-url="$(BASE_URL)" --junitxml="$(E2E_RUN_DIR)/junit.xml" --screenshot=only-on-failure --output="$(E2E_RUN_DIR)/playwright"

