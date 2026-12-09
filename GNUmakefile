# Git Bash (Windows) / Linux, Docker z kontenerami Linux.
SHELL := bash
.DEFAULT_GOAL := all
.NOTPARALLEL:
BASE_URL ?= https://localhost/
TOOLS_IMAGE := grozne-noze-import:local
TEST_IMAGE := grozne-noze-test:local
COMPOSE := docker compose -f deploy/compose.yaml

# Git Bash zwykle tlumaczy /project na sciezke Windows. Docker potrzebuje
# natywnej sciezki zrodlowej, ale linuksowych sciezek wewnatrz kontenera.
ifeq ($(OS),Windows_NT)
export MSYS2_ARG_CONV_EXCL := *
export MSYS_NO_PATHCONV := 1
REPO_PATH = $$(pwd -W)
SOCKET_SETUP = socket=/var/run/docker.sock; access=()
USER_FLAGS =
else
REPO_PATH = $$(pwd -P)
SOCKET_SETUP = endpoint="$${DOCKER_HOST:-$$(docker context inspect --format '{{.Endpoints.docker.Host}}')}"; \
  case "$$endpoint" in unix://*) socket="$${endpoint\#unix://}";; *) echo 'Wymagany lokalny Docker Engine.' >&2; exit 1;; esac; \
  test -S "$$socket"; access=(--group-add "$$(stat -c %g "$$socket")")
USER_FLAGS = --user "$$(id -u):$$(id -g)"
endif

define IMPORT_IMAGE_FILE
FROM docker:cli AS cli
FROM python:3.12-slim-bookworm
COPY --from=cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=cli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose
RUN apt-get update && apt-get install -y --no-install-recommends git make curl unzip && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
endef
export IMPORT_IMAGE_FILE

define TEST_IMAGE_FILE
FROM python:3.12-slim-bookworm
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
COPY requirements.txt /tmp/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r /tmp/requirements.txt && python -m playwright install --with-deps chromium && chmod -R a+rX /ms-playwright
endef
export TEST_IMAGE_FILE

.PHONY: all up init import import-setup test backup dump restore
all: up init import

up:
	$(COMPOSE) up -d --build

import-setup:
	@printf '%s\n' "$$IMPORT_IMAGE_FILE" | docker build -t "$(TOOLS_IMAGE)" -f - importer

# Oba kontenery widza sklep pod https://localhost przez jego przestrzen sieciowa.
init import: import-setup
	@set -eu; $(SOCKET_SETUP); repo="$(REPO_PATH)"; \
	shop=$$($(COMPOSE) ps -q prestashop); test -n "$$shop" || { echo 'Uruchom make up.' >&2; exit 1; }; \
	project=$$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' "$$shop"); \
	docker run --rm --network "container:$$shop" $(USER_FLAGS) "$${access[@]}" \
	  -e PYTHONUNBUFFERED=1 -e HOME=/tmp -e COMPOSE_PROJECT_NAME="$$project" -v "$$socket:/var/run/docker.sock" \
	  -v "$$repo:/project" -v "$$repo/deploy:/source-deploy:ro" --tmpfs /project/deploy:mode=1777 -w /project \
	  "$(TOOLS_IMAGE)" bash -ec 'cp -R /source-deploy/. deploy/; \
	    find deploy -type f \( -name "*.sh" -o -name "*.patch" \) -exec sed -i "s/\r$$//" {} +; \
	    exec make -f Makefile "$$1" PYTHON=python3 IMPORTER_PYTHON=/usr/local/bin/python -o importer/.venv/.installed' _ "$@"

test:
	@printf '%s\n' "$$TEST_IMAGE_FILE" | docker build -t "$(TEST_IMAGE)" -f - tests
	@set -eu; repo="$(REPO_PATH)"; shop=$$($(COMPOSE) ps -q prestashop); network=(); \
	if [[ -n "$$shop" ]]; then network=(--network "container:$$shop"); fi; \
	mkdir -p artifacts; output=$$(mktemp -d artifacts/run-XXXXXXXX); \
	docker run --rm "$${network[@]}" $(USER_FLAGS) -e HOME=/tmp \
	  -e E2E_RUN_DIR="$$output" -v "$$repo:/project" -w /project "$(TEST_IMAGE)" \
	  python -m pytest tests/ --browser chromium --base-url="$(BASE_URL)" \
	  --junitxml="$$output/junit.xml" --screenshot=only-on-failure --output="$$output/playwright"

backup dump restore:
	$(MAKE) -f Makefile $@

# Osobny katalog dla nowego pobrania chroni katalog używany przez importer.
SCRAPER_LIMIT ?= 1000
SCRAPER_OUTPUT ?= artifacts/scraper/results
SCRAPER_IMAGE := grozne-noze-scraper:local

define SCRAPER_IMAGE_FILE
FROM python:3.12-slim-bookworm
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
endef
export SCRAPER_IMAGE_FILE

.PHONY: scraper scraper-test scraper-image
scraper-image:
	@printf '%s\n' "$$SCRAPER_IMAGE_FILE" | docker build -t "$(SCRAPER_IMAGE)" -f - scraper

scraper: scraper-image
	docker run --rm $(USER_FLAGS) -e HOME=/tmp -v "$(REPO_PATH):/project" -w /project "$(SCRAPER_IMAGE)" \
	  python -m scraper --limit "$(SCRAPER_LIMIT)" --output "$(SCRAPER_OUTPUT)" \
	  --assets scraper-assets --cache .scraper-cache

scraper-test: scraper-image
	docker run --rm $(USER_FLAGS) -e HOME=/tmp -v "$(REPO_PATH):/project" -w /project "$(SCRAPER_IMAGE)" \
	  python -m pytest scraper/tests -q