"""Apply the exported single-shop Polish storefront after a local catalog import."""
import json
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

DEPLOY = Path(__file__).resolve().parent
DATA = DEPLOY / "storefront"
COMPOSE = ["docker", "compose", "-f", str(DEPLOY / "compose.yaml"), "exec", "-T"]
MYSQL = [
    *COMPOSE, "db", "sh", "-ec",
    'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; exec mysql --user=root --default-character-set=utf8mb4 -NB "$MYSQL_DATABASE"',
]


def sql_value(value):
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    return "CONVERT(X'" + value.encode().hex() + "' USING utf8mb4)"


def query(sql):
    return subprocess.run(MYSQL, input=sql.encode(), stdout=subprocess.PIPE,
                          check=True).stdout.decode().splitlines()


def category_ids(settings, rows, home):
    lookup = {(int(parent), name): int(cid) for cid, parent, name in rows}
    ids = {2: home}
    for cat in settings["categories"]:
        parent = ids[cat["parent"]]
        ids[cat["id_category"]] = lookup[parent, cat["name"]]
    return ids


def upload_files(ids):
    with tempfile.TemporaryFile() as stream:
        with tarfile.open(fileobj=stream, mode="w") as archive:
            for path in sorted((DATA / "files").rglob("*")):
                if not path.is_file():
                    continue
                name = path.relative_to(DATA / "files").as_posix()
                m = re.fullmatch(r"img/c/(\d+)([._-].*)", name)
                if m:
                    name = f"img/c/{ids[int(m[1])]}{m[2]}"
                info = archive.gettarinfo(str(path), arcname=name)
                info.uid = info.gid = 33  # www-data w kontenerze PrestaShop
                info.uname = info.gname = "www-data"
                info.mode = 0o644
                with path.open("rb") as source:
                    archive.addfile(info, source)
        stream.seek(0)
        subprocess.run(
            [*COMPOSE, "--user", "root", "prestashop",
             "tar", "--numeric-owner", "-xf", "-", "-C", "/var/www/html"],
            stdin=stream,
            check=True,
)


def apply():
    settings = json.loads((DATA / "settings.json").read_text(encoding="utf-8"))
    shop_rows = query("SELECT id_shop,id_category FROM ps_shop WHERE active=1 AND deleted=0")
    if len(shop_rows) != 1:
        raise ValueError("Oczekiwano jednego aktywnego sklepu.")
    shop, home = map(int, shop_rows[0].split())
    lang = int(query("SELECT id_lang FROM ps_lang WHERE iso_code='pl'")[0])
    rows = query(f"SELECT c.id_category,c.id_parent,l.name FROM ps_category c JOIN ps_category_lang l USING(id_category) WHERE l.id_shop={shop} AND l.id_lang={lang}")
    ids = category_ids(settings, [r.split("\t", 2) for r in rows], home)
    upload_files(ids)
    sql = ["START TRANSACTION"]
    def update(table, values, where):
        fields = ", ".join(f"`{k}`={sql_value(v)}" for k,v in values.items())
        sql.append(f"UPDATE ps_{table} SET {fields} WHERE {where}")

    update("shop", {"theme_name":"grozne-noze"}, f"id_shop={shop}")
    for cat in settings["categories"]:
        update("category_lang", {"description":cat["description"], "additional_description":cat["additional_description"]},
               f"id_shop={shop} AND id_lang={lang} AND id_category={ids[cat['id_category']]}")
    config = dict(settings["config"])
    config["MOD_BLOCKTOPMENU_ITEMS"] = ",".join(f"CAT{ids[i]}" for i in settings["menu"])
    for key,value in config.items():
        update("configuration", {"value":value}, f"name={sql_value(key)} AND (id_shop IS NULL OR id_shop={shop})")
    for key,value in settings["banner"].items():
        if key == "BANNER_LINK":
            slug = next(c["link_rewrite"] for c in settings["categories"] if c["id_category"] == 4)
            value = f"https://localhost/{ids[4]}-{slug}"
        sql.append(f"INSERT INTO ps_configuration_lang (id_configuration,id_lang,value,date_upd) SELECT id_configuration,{lang},{sql_value(value)},NOW() FROM ps_configuration WHERE name={sql_value(key)} AND (id_shop IS NULL OR id_shop={shop}) ON DUPLICATE KEY UPDATE value=VALUES(value),date_upd=NOW()")
    for block in settings["links"]:
        update("link_block", {"content":block["content"]}, f"id_link_block={block['id_link_block']}")
    for block in settings["linkLang"]:
        update("link_block_lang", {"name":block["name"]}, f"id_link_block={block['id_link_block']} AND id_lang={lang}")
    for item in settings["trust"]:
        update("psreassurance", {k:item[k] for k in ("icon","custom_icon","status","position","type_link","id_cms")}, f"id_psreassurance={item['id_psreassurance']}")
    for item in settings["trustLang"]:
        update("psreassurance_lang", {k:item[k].strip() for k in ("title","description","link")}, f"id_psreassurance={item['id_psreassurance']} AND id_lang={lang}")
    disabled = "'ps_customtext','ps_emailsubscription','ps_imageslider'"
    sql.append(f"DELETE ms FROM ps_module_shop ms JOIN ps_module m USING(id_module) WHERE ms.id_shop={shop} AND m.name IN ({disabled})")
    sql.append(f"UPDATE ps_module SET active=0 WHERE name IN ({disabled})")
    query(";\n".join([*sql,"COMMIT;"]))
    subprocess.run([*COMPOSE,"--user","www-data","--workdir","/var/www/html","prestashop","php","-r",
                    "require 'config/config.inc.php'; Tools::clearAllCache();"], check=True)
    print("Zastosowano wygląd sklepu.")


if __name__ == "__main__":
    apply()
