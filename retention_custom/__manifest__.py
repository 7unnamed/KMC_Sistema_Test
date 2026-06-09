# -*- coding: utf-8 -*-
{
    'name': "Personalizacion Retencion - Brain Consulting",

    'summary': """
        "Personalizacion Retencion - Brain Consulting
        """,
    'author': "Mayra Mendoza - mayrasthepany@gmail.com",
    'category': 'Sales Management',
    'version': '14.1.0.0',
    'license': 'LGPL-3',
    'depends': ['base',  'l10n_pe_ple','account', 'brainconsulting_pagos', 'programacion_pago'],
    'data': [
        'views/account_move_views.xml',
        'views/res_partner.xml',
        'wizard/retenciones_excel_views.xml',
        'views/menu_views.xml',
        'security/ir.model.access.csv',
        'views/account_payment.xml',
    ],
}
