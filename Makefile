include .env
export

ifeq ($(OS),Windows_NT)
PYTHON := py -3
IMPORTER_PYTHON := importer/.venv/Scripts/python.exe
else
PYTHON := python3
IMPORTER_PYTHON := importer/.venv/bin/python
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