-- Ustawienia sklepu z repozytorium. Zastosuj po instalacji PrestaShop.
-- Język, kraj i domyślną walutę ustawia polski instalator z compose.yaml.
-- Lista zawiera wyłącznie jawne ustawienia globalne.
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
    ('PS_SHIPPING_FREE_PRICE', '0'),
    ('PS_SHIPPING_FREE_WEIGHT', '0'),
    ('PS_SHIPPING_METHOD', '1'),
    ('PS_WEIGHT_UNIT', 'kg'),
    ('PS_INVOICE', '1'),
    ('PS_TAX', '1'),
    ('PS_WEBSERVICE', '1');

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
COMMIT;
