<?php
// Uruchamiane przez importer w kontenerze PrestaShop, przez stdin.
require getcwd() . '/config/config.inc.php';

const BLADE_LENGTH = 'Długość ostrza';

$stderr = fopen('php://stderr', 'wb');
$shopId = (int) Configuration::get('PS_SHOP_DEFAULT');
Shop::setContext(Shop::CONTEXT_SHOP, $shopId);
$context = Context::getContext();
$context->shop = new Shop($shopId);
$context->country = new Country((int) Configuration::get('PS_COUNTRY_DEFAULT'));
$context->currency = Currency::getDefaultCurrency();
$context->cart = new Cart();

$db = Db::getInstance();
$lock = _DB_NAME_ . ':d3-variants';
if ((int) $db->getValue("SELECT GET_LOCK('" . pSQL($lock) . "', 30)", false) !== 1) {
    fwrite($stderr, "Trwa inny import wariantów.\n");
    exit(1);
}

$exitCode = 0;
try {
    $payload = json_decode($argv[1], true, 512, JSON_THROW_ON_ERROR);
    if (!$db->execute('START TRANSACTION')) {
        throw new RuntimeException('Nie można uruchomić transakcji wariantów.');
    }

    if (!Configuration::updateGlobalValue('PS_COMBINATION_FEATURE_ACTIVE', 1)) {
        throw new RuntimeException('Nie można włączyć kombinacji w sklepie.');
    }
    $languageId = (int) Configuration::get('PS_LANG_DEFAULT');
    $languages = array_column(Language::getLanguages(false, $shopId), 'id_lang');
    $groupId = bladeLengthGroup($languageId, $languages);
    $attributeIds = array_column(AttributeGroup::getAttributes($languageId, $groupId), 'id_attribute', 'name');
    $lines = [];

    foreach ($payload as $row) {
        $productId = (int) $row['id'];
        $product = new Product($productId, false, null, $shopId);
        if (!Validate::isLoadedObject($product) || !$product->isAssociatedToShop($shopId)
            || $product->getType() !== Product::PTYPE_SIMPLE) {
            throw new RuntimeException("Nie można dodać wariantów do produktu #$productId.");
        }

        $variants = $row['variants'];
        $references = array_column($variants, 'reference');
        $existing = [];
        foreach ($product->getAttributeCombinations($languageId) as $combination) {
            $reference = $combination['reference'];
            if (!in_array($reference, $references, true) || isset($existing[$reference])) {
                throw new RuntimeException("Produkt #$productId ma inne kombinacje niż zapisane w imporcie.");
            }
            $existing[$reference] = $combination;
        }

        // Stara karta drugiej długości zachowuje ID i historię zamówień.
        $legacyId = (int) Product::getIdByReference($variants[1]['reference']);
        $legacy = $legacyId ? new Product($legacyId, false, null, $shopId) : null;
        if ($legacy && !$legacy->isAssociatedToShop($shopId)) {
            $legacy = null;
        }
        if ($legacy && $legacy->active
            && ($legacy->getType() !== Product::PTYPE_SIMPLE || $legacy->hasCombinations())) {
            throw new RuntimeException("Stara karta #$legacyId zawiera własne warianty lub jest zestawem.");
        }
        $previousStocks = [
            $product->active && !$existing
                ? StockAvailable::getQuantityAvailableByProduct($productId, 0, $shopId)
                : null,
            $legacy && $legacy->active
                ? StockAvailable::getQuantityAvailableByProduct($legacyId, 0, $shopId)
                : null,
        ];

        $defaultCombinationId = null;
        $summary = [];
        foreach ($variants as $index => $variant) {
            $length = $variant['length'];
            $attributeIds[$length] ??= bladeLengthValue($groupId, $length, $languages);
            $attributeId = (int) $attributeIds[$length];

            $reference = $variant['reference'];
            $saved = $existing[$reference] ?? null;
            if ($saved && (int) $saved['id_attribute'] !== $attributeId) {
                throw new RuntimeException("Wariant $reference ma w sklepie inną wartość długości.");
            }

            $combination = new Combination($saved ? (int) $saved['id_product_attribute'] : null, null, $shopId);
            $combination->id_product = $productId;
            $combination->reference = $reference;
            $combination->price = (float) $variant['price_impact'];
            $combination->weight = (float) $variant['weight_impact'];
            $combination->default_on = $index === 0;
            if (!$combination->save() || (!$saved && !$combination->setAttributes([$attributeId]))) {
                throw new RuntimeException("Nie można zapisać wariantu $reference.");
            }

            if (!$saved) {
                $quantity = $previousStocks[$index] ?? (int) $variant['initial_stock'];
                StockAvailable::setQuantity($productId, (int) $combination->id, $quantity, $shopId, false);
                if (StockAvailable::getQuantityAvailableByProduct($productId, (int) $combination->id, $shopId) !== $quantity) {
                    throw new RuntimeException("Nie można zapisać stanu wariantu $reference.");
                }
            }

            $defaultCombinationId ??= (int) $combination->id;
            $stock = StockAvailable::getQuantityAvailableByProduct($productId, (int) $combination->id, $shopId);
            $summary[] = "$length ($reference) — $stock szt.";
        }

        $product->price = (float) $row['price_net'];
        $product->weight = (float) $row['weight_kg'];
        $product->id_tax_rules_group = (int) $row['tax_group_id'];
        $product->active = true;
        $product->setFieldsToUpdate(['price' => true, 'weight' => true, 'id_tax_rules_group' => true, 'active' => true]);
        if (!$product->setDefaultAttribute($defaultCombinationId)
            || !$product->update()
            || ($legacy && $legacy->active && !$legacy->toggleStatus())) {
            throw new RuntimeException("Nie można opublikować wariantów produktu #$productId.");
        }
        $lines[] = "#$productId " . implode(' | ', $summary);
    }

    if (!$db->execute('COMMIT')) {
        throw new RuntimeException('Nie można zatwierdzić wariantów.');
    }
    printf("Produkty z wariantami (%d):\n%s\n", count($lines), implode("\n", $lines));
} catch (Throwable $error) {
    $db->execute('ROLLBACK');
    fwrite($stderr, $error->getMessage() . PHP_EOL);
    $exitCode = 1;
} finally {
    $db->getValue("SELECT RELEASE_LOCK('" . pSQL($lock) . "')", false);
}
exit($exitCode);

function bladeLengthGroup(int $languageId, array $languages): int
{
    foreach (AttributeGroup::getAttributesGroups($languageId) as $group) {
        if ($group['name'] === BLADE_LENGTH && $group['group_type'] === 'select') {
            return (int) $group['id_attribute_group'];
        }
    }

    $group = new AttributeGroup();
    $group->group_type = 'select';
    $group->name = $group->public_name = array_fill_keys($languages, BLADE_LENGTH);
    if (!$group->add()) {
        throw new RuntimeException('Nie można utworzyć atrybutu długości ostrza.');
    }

    return (int) $group->id;
}

function bladeLengthValue(int $groupId, string $length, array $languages): int
{
    $attribute = new ProductAttribute();
    $attribute->id_attribute_group = $groupId;
    $attribute->name = array_fill_keys($languages, $length);
    if (!$attribute->add()) {
        throw new RuntimeException("Nie można utworzyć długości $length.");
    }

    return (int) $attribute->id;
}
