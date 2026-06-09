{
    'name': 'Conceptos Tesoreria Pagos',
    'version': '14.0',
    'summary': 'account',
    'depends': ['base', 'account'],
    'data': [
        'security/ir.model.access.csv',
        'views/conceptos_pagos_tesoreria_views.xml',
        'views/account_payment.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
