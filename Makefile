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

ifeq ($(MAKECMDGOALS),test)
export E2E_RUN_DIR := artifacts/$(shell $(PYTHON) -c "from datetime import datetime; print(datetime.now().strftime('%Y%m%d-%H%M%S-%f'))")
endif

$(TEST_PYTHON):
	$(PYTHON) -m venv tests/.venv
	"$(TEST_PYTHON)" -m pip install -r tests/requirements.txt
	"$(TEST_PYTHON)" -m playwright install chromium

.PHONY: test
test: $(TEST_PYTHON)
	"$(TEST_PYTHON)" -m pytest tests/ --browser chromium --base-url="$(BASE_URL)" --junitxml="$(E2E_RUN_DIR)/junit.xml" --screenshot=only-on-failure --output="$(E2E_RUN_DIR)/playwright"