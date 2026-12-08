-- Ustawienia sklepu z repozytorium. Zastosuj po instalacji PrestaShop.
-- Język, kraj i domyślną walutę ustawia polski instalator z compose.yaml.
-- Plik zawiera tylko jawne ustawienia i konfigurację przewoźników.
CREATE TEMPORARY TABLE shop_settings (
    name VARCHAR(254) PRIMARY KEY,
    value TEXT NOT NULL
) DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

INSERT INTO shop_settings (name, value) VALUES
    ('PS_REWRITING_SETTINGS', '1'),
    ('PS_CANONICAL_REDIRECT', '1'),
    ('PS_SSL_ENABLED', '1'),
    ('PS_SSL_ENABLED_EVERYWHERE', '1'),
    ('PS_MAIL_METHOD', '2'),
    ('PS_MAIL_SERVER', 'mailpit'),
    ('PS_MAIL_SMTP_PORT', '1025'),
    ('PS_MAIL_SMTP_ENCRYPTION', 'off'),
    ('PS_MAIL_TYPE', '3'),
    ('PS_CUSTOMER_CREATION_EMAIL', '1'),
    ('PS_SHIPPING_HANDLING', '2'),
    ('PS_SHIPPING_FREE_PRICE', '2000'),
    ('PS_SHIPPING_FREE_WEIGHT', '0'),
    ('PS_SHIPPING_METHOD', '1'),
    ('PS_WEIGHT_UNIT', 'kg'),
    ('PS_INVOICE', '1'),
    ('PS_TAX', '1'),
    ('PS_WEBSERVICE', '1');

CREATE TEMPORARY TABLE shop_couriers (
    name VARCHAR(64) PRIMARY KEY,
    delay VARCHAR(512) NOT NULL,
    price DECIMAL(20,6) NOT NULL,
    id_carrier INT UNSIGNED
) DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

-- Stawki netto i terminy z konfiguracji na mainie.
INSERT INTO shop_couriers (name, delay, price) VALUES
    ('Kurier Standard', '2–3 dni robocze', 12.00),
    ('Kurier Express', '1 dzień roboczy', 18.00);

START TRANSACTION;
UPDATE ps_configuration AS config
JOIN shop_settings AS settings ON settings.name = config.name
SET config.value = settings.value, config.date_upd = NOW()
WHERE config.id_shop_group IS NULL AND config.id_shop IS NULL;

INSERT INTO ps_configuration (name, value, date_add, date_upd)
SELECT settings.name, settings.value, NOW(), NOW()
FROM shop_settings AS settings
LEFT JOIN ps_configuration AS config
    ON config.name = settings.name
    AND config.id_shop_group IS NULL AND config.id_shop IS NULL
WHERE config.id_configuration IS NULL;

-- Identyfikatory przydziela lokalna baza. Przy kolejnym init użyj tych samych kurierów.
INSERT INTO ps_carrier (id_reference, name, url, active, shipping_handling,
                        range_behavior, shipping_method, max_weight)
SELECT 0, setup.name, '', 1, 0, 1, 1, 50
FROM shop_couriers AS setup
LEFT JOIN ps_carrier AS carrier ON carrier.name = setup.name AND carrier.deleted = 0
WHERE carrier.id_carrier IS NULL;

UPDATE shop_couriers AS setup
SET setup.id_carrier = (
    SELECT MAX(carrier.id_carrier)
    FROM ps_carrier AS carrier
    WHERE carrier.name = setup.name AND carrier.deleted = 0
);

UPDATE ps_carrier AS carrier
JOIN shop_couriers AS setup ON setup.id_carrier = carrier.id_carrier
SET carrier.id_reference = carrier.id_carrier
WHERE carrier.id_reference = 0;

SET @shop_id = (SELECT MIN(id_shop) FROM ps_shop WHERE active = 1 AND deleted = 0);
SET @poland_zone = (SELECT id_zone FROM ps_country WHERE iso_code = 'PL' LIMIT 1);
SET @shipping_tax = (
    SELECT MIN(rules.id_tax_rules_group)
    FROM ps_tax_rules_group AS rules
    JOIN ps_tax_rule AS rule ON rule.id_tax_rules_group = rules.id_tax_rules_group
    JOIN ps_tax AS tax ON tax.id_tax = rule.id_tax AND tax.active = 1 AND tax.deleted = 0
    JOIN ps_country AS country ON country.id_country = rule.id_country AND country.iso_code = 'PL'
    WHERE tax.rate = 23 AND rules.active = 1 AND rules.deleted = 0
);

INSERT IGNORE INTO ps_carrier_shop (id_carrier, id_shop)
SELECT id_carrier, @shop_id FROM shop_couriers;

INSERT IGNORE INTO ps_carrier_lang (id_carrier, id_shop, id_lang, delay)
SELECT courier.id_carrier, @shop_id, lang.id_lang, courier.delay
FROM shop_couriers AS courier
JOIN ps_lang_shop AS lang ON lang.id_shop = @shop_id;

INSERT IGNORE INTO ps_carrier_group (id_carrier, id_group)
SELECT courier.id_carrier, shop_group.id_group
FROM shop_couriers AS courier
JOIN ps_group_shop AS shop_group ON shop_group.id_shop = @shop_id;

INSERT IGNORE INTO ps_carrier_zone (id_carrier, id_zone)
SELECT id_carrier, @poland_zone FROM shop_couriers;

INSERT IGNORE INTO ps_carrier_tax_rules_group_shop (id_carrier, id_tax_rules_group, id_shop)
SELECT id_carrier, @shipping_tax, @shop_id FROM shop_couriers WHERE @shipping_tax IS NOT NULL;

-- Górna granica zakresu jest wyłączna. max_weight nadal wynosi 50 kg.
UPDATE IGNORE ps_range_weight AS weights
JOIN shop_couriers AS courier ON courier.id_carrier = weights.id_carrier
SET weights.delimiter2 = 50.000001
WHERE weights.delimiter1 = 0 AND weights.delimiter2 = 50;

INSERT IGNORE INTO ps_range_weight (id_carrier, delimiter1, delimiter2)
SELECT id_carrier, 0, 50.000001 FROM shop_couriers;

INSERT INTO ps_delivery (id_carrier, id_range_weight, id_zone, price)
SELECT courier.id_carrier, weights.id_range_weight, @poland_zone, courier.price
FROM shop_couriers AS courier
JOIN ps_range_weight AS weights
    ON weights.id_carrier = courier.id_carrier AND weights.delimiter1 = 0 AND weights.delimiter2 = 50.000001
LEFT JOIN ps_delivery AS delivery
    ON delivery.id_carrier = courier.id_carrier
    AND delivery.id_range_weight = weights.id_range_weight AND delivery.id_zone = @poland_zone
WHERE delivery.id_delivery IS NULL;

-- Powiązania metod płatności używają id_reference, a nie id_carrier.
INSERT IGNORE INTO ps_module_carrier (id_module, id_shop, id_reference)
SELECT module.id_module, @shop_id, carrier.id_reference
FROM shop_couriers AS courier
JOIN ps_carrier AS carrier ON carrier.id_carrier = courier.id_carrier
JOIN ps_module AS module ON module.name IN ('ps_cashondelivery', 'ps_wirepayment');

-- Faktura dostępna już przy statusie oczekiwania na płatność przy odbiorze.
UPDATE ps_order_state AS state
JOIN ps_configuration AS config ON config.name = 'PS_OS_COD_VALIDATION'
    AND config.id_shop_group IS NULL AND config.id_shop IS NULL
    AND state.id_order_state = CAST(config.value AS UNSIGNED)
SET state.invoice = 1;

-- Wyłącz domyślne dostawy demo z pominięciem odbioru osobistego.
UPDATE ps_carrier SET active = 0
WHERE name IN ('My carrier', 'My cheap carrier', 'My light carrier') AND is_module = 0;

COMMIT;
