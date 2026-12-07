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

dump:
	docker compose -f deploy/compose.yaml exec db mysqldump -u $(DB_USER) -p$(DB_PASSWD) $(DB_NAME) > deploy/init.sql

init:
	cat deploy/init.sql | docker compose -f deploy/compose.yaml exec -T db mysql -u $(DB_USER) -p$(DB_PASSWD) $(DB_NAME)

$(IMPORTER_PYTHON):
	$(PYTHON) -m venv importer/.venv
	$(IMPORTER_PYTHON) -m pip install -r importer/requirements.txt

import-setup:
	$(PYTHON) -m venv importer/.venv
	$(IMPORTER_PYTHON) -m pip install -r importer/requirements.txt

import: $(IMPORTER_PYTHON)
	$(IMPORTER_PYTHON) importer/main.py

BASE_URL ?= https://localhost

.PHONY: test-setup test

test-setup:
	$(PYTHON) -m venv tests/.venv
	"$(TEST_PYTHON)" -m pip install -r tests/requirements.txt
	"$(TEST_PYTHON)" -m playwright install chromium

test:
	"$(TEST_PYTHON)" -m pytest tests/ --browser chromium --base-url="$(BASE_URL)" --junitxml=artifacts/junit.xml --screenshot=only-on-failure --output=artifacts/playwright