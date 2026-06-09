# -*- coding: utf-8 -*-
{
    'name': "Personalizaciones Brainconsulting pagos",
    'summary': "Personalizaciones Brainconsulting pagos",
    'author': "Eduardo Velaochaga",
    'category': 'Brainconsulting',
    'version': '20231220',
    'license': 'GPL-3',
    'depends': [
        'bi_payment_double_approval',
        'ssp_account_payment_multi',
        'partner_bank_code',
        'payment_analytic',
        'programacion_pago',
        'aprobacion_gerencia',
    ],
    'data': [
        'security/security.xml',
        'data/cron.xml',
        'security/ir.model.access.csv',
        'views/account_views.xml',
        'wizard/reporte_excel_pagos.xml',
        'wizard/aplicar_pago_wizard_views.xml',
        'views/account_move_views.xml',
        'wizard/aplicar_pago_cliente_wizard_views.xml',
    ],
}
