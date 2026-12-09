<?php
// Uruchamiane przez importer w kontenerze PrestaShop, przez stdin.
require getcwd() . '/config/config.inc.php';

const D3_REDUCTION = 0.10;
const NO_DATE_LIMIT = '0000-00-00 00:00:00';

$stderr = fopen('php://stderr', 'wb');
$target = (int) $argv[1];
$productIds = array_values(array_unique(array_map('intval', array_slice($argv, 2))));
sort($productIds);

$context = Context::getContext();
$shopId = (int) Configuration::get('PS_SHOP_DEFAULT');
Shop::setContext(Shop::CONTEXT_SHOP, $shopId);
$context->shop = new Shop($shopId);
$context->country = new Country((int) Configuration::get('PS_COUNTRY_DEFAULT'));
$context->currency = Currency::getDefaultCurrency();
$context->cart = new Cart();

$module = Module::getInstanceByName('omnifree');
if (!$module || !$module->isEnabledForShopContext() || !is_callable([$module, 'getLowestPriceFor30Days'])) {
    fwrite($stderr, "Uruchom make init, aby zainstalować poprawiony Omnibus Free.\n");
    exit(1);
}

$db = Db::getInstance();
$lock = _DB_NAME_ . ':d3-promotions';
if ((int) $db->getValue("SELECT GET_LOCK('" . pSQL($lock) . "', 30)", false) !== 1) {
    fwrite($stderr, "Trwa inny import promocji.\n");
    exit(1);
}

$promotions = [];
$exitCode = 0;
try {
    if (!$db->execute('START TRANSACTION')) {
        throw new RuntimeException('Nie można uruchomić transakcji.');
    }
    foreach ($productIds as $productId) {
        $product = new Product($productId, false, null, $shopId);
        if (!$product->active || !$product->available_for_order || !$product->show_price || $product->price <= 0
            || $product->getType() !== Product::PTYPE_SIMPLE || $product->hasCombinations()
            || StockAvailable::getQuantityAvailableByProduct($productId, 0, $shopId) <= 0) {
            continue;
        }

        $rules = SpecificPrice::getByProductId($productId, false, 0);
        if ($rules === false) {
            throw new RuntimeException("Nie można odczytać cen specjalnych produktu #$productId.");
        }
        $existing = count($rules) === 1 && d3RuleMatches($rules[0], $shopId);
        $specificPrice = null;
        $withTax = (bool) Configuration::get(omnifree::CFG_INCLUDE_TAX);
        $price = (float) Product::getPriceStatic($productId, $withTax, 0, 6, null, false, true, 1, false, 0, 0, null, $specificPrice);
        if (!$existing && ($rules || $specificPrice || $price <= 0)) {
            continue;
        }

        if (!$existing) {
            if (!$db->execute('SAVEPOINT d3_product')) {
                throw new RuntimeException("Nie można otworzyć punktu zapisu dla produktu #$productId.");
            }
            $rule = new SpecificPrice();
            $rule->id_product = $productId;
            $rule->id_shop = $shopId;
            $rule->id_shop_group = $rule->id_product_attribute = $rule->id_cart = 0;
            $rule->id_currency = $rule->id_country = $rule->id_group = $rule->id_customer = 0;
            $rule->id_specific_price_rule = 0;
            $rule->from_quantity = 1;
            $rule->price = -1;
            $rule->reduction = D3_REDUCTION;
            $rule->reduction_type = 'percentage';
            $rule->reduction_tax = 1;
            $rule->from = $rule->to = NO_DATE_LIMIT;
            if (!$rule->add()) {
                throw new RuntimeException("Nie można zapisać rabatu produktu #$productId.");
            }
            $price = (float) Product::getPriceStatic($productId, $withTax, 0, 6, null, false, true, 1, false, 0, 0, null, $specificPrice);
        }

        $ruleId = $existing ? (int) $rules[0]['id_specific_price'] : (int) $rule->id;
        $lowest = (int) ($specificPrice['id_specific_price'] ?? 0) === $ruleId
            ? $module->getLowestPriceFor30Days($productId, 0, $price)
            : null;
        if ($lowest === null) {
            if (!$existing) {
                if (!$db->execute('ROLLBACK TO SAVEPOINT d3_product')) {
                    throw new RuntimeException("Nie można cofnąć rabatu produktu #$productId.");
                }
                Configuration::resetStaticCache();
                SpecificPrice::flushCache();
            }
            continue;
        }

        $promotions[] = sprintf('#%d %s | cena %.2f | minimum %.2f', $productId, $product->reference, $price, $lowest);
        if (count($promotions) === $target) {
            break;
        }
    }

    if (count($promotions) !== $target) {
        throw new RuntimeException(sprintf(
            'Potwierdzono historię dla %d z %d wymaganych promocji. Sprawdź zapis cen przed obniżką i istniejące rabaty.',
            count($promotions),
            $target
        ));
    }
    if (!$db->execute('COMMIT')) {
        throw new RuntimeException('Nie można zatwierdzić promocji.');
    }
    printf("Promocje D3 (%d):\n%s\n", $target, implode("\n", $promotions));
} catch (Throwable $error) {
    $db->execute('ROLLBACK');
    fwrite($stderr, $error->getMessage() . PHP_EOL);
    $exitCode = 1;
} finally {
    $db->getValue("SELECT RELEASE_LOCK('" . pSQL($lock) . "')", false);
}
exit($exitCode);

function d3RuleMatches(array $rule, int $shopId): bool
{
    return (int) $rule['id_shop'] === $shopId
        && (int) $rule['id_product_attribute'] === 0
        && (int) $rule['id_currency'] === 0
        && (int) $rule['id_country'] === 0
        && (int) $rule['id_group'] === 0
        && (int) $rule['id_customer'] === 0
        && (int) $rule['id_specific_price_rule'] === 0
        && (int) $rule['from_quantity'] === 1
        && (float) $rule['price'] === -1.0
        && $rule['reduction_type'] === 'percentage'
        && (float) $rule['reduction'] === D3_REDUCTION
        && $rule['from'] === NO_DATE_LIMIT
        && $rule['to'] === NO_DATE_LIMIT;
}
