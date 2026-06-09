# -*- coding: utf-8 -*-
{
    "name": "Registro de Pagos",
    "version": "20230824",
    "author": "Roberto Guerra",
    "license": "AGPL-3",
    "category": "Account",
    "depends": [
        "account",
        "l10n_pe_currency",
        "detraccion_pe",
        "user_location",
        'l10n_pe_edi_odoofact',
        'partner_bank_code',
    ],
    "data": [
        'views/account_payment.xml',
        'views/res_config_settings_views.xml',
        'views/res_users_views.xml',
    ],
    "installable": True,
    "auto_install": False,
}
