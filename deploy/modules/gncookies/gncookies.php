<?php
if (!defined('_PS_VERSION_')) {
    exit;
}

class GnCookies extends Module
{
    public function __construct()
    {
        $this->name = 'gncookies';
        $this->tab = 'front_office_features';
        $this->version = '1.0.0';
        $this->author = 'Grozne Noze';
        $this->need_instance = 0;
        $this->ps_versions_compliancy = [
            'min' => '8.0.0',
            'max' => _PS_VERSION_,
        ];
        $this->bootstrap = true;

        parent::__construct();

        $this->displayName = 'Informacja o plikach cookies';
        $this->description = 'Wyświetla baner informacyjny o plikach cookies w sklepie.';
    }

    public function install()
    {
        return parent::install()
            && $this->registerHook('actionFrontControllerSetMedia')
            && $this->registerHook('displayBeforeBodyClosingTag');
    }

    public function hookActionFrontControllerSetMedia()
    {
        $this->context->controller->registerStylesheet(
            'module-gncookies-style',
            'modules/' . $this->name . '/views/css/gncookies.css',
            [
                'media' => 'all',
                'priority' => 150,
            ]
        );

        $this->context->controller->registerJavascript(
            'module-gncookies-script',
            'modules/' . $this->name . '/views/js/gncookies.js',
            [
                'position' => 'bottom',
                'priority' => 150,
            ]
        );
    }

    public function hookDisplayBeforeBodyClosingTag()
    {
        return $this->display(__FILE__, 'views/templates/hook/banner.tpl');
    }
}
