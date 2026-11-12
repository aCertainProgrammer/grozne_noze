include .env
export

dump:
	docker compose -f deploy/compose.yaml exec db mysqldump -u $(DB_USER) -p$(DB_PASSWD) $(DB_NAME) > deploy/init.sql

init:
	cat deploy/init.sql | docker compose -f deploy/compose.yaml exec -T db mysql -u $(DB_USER) -p$(DB_PASSWD) $(DB_NAME)