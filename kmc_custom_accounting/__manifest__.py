# -*- coding:utf-8 -*-
{
    'name': 'Personalizaciones cliente KMC Facturacion',
    'version': '1.0',
    'category': 'KMC',
    'author': 'Mayra Mendoza',
    'license': 'AGPL-3',
    'depends': [
        'account', 'bi_payment_double_approval',
        ],
    "data": [
        'views/account_move_views.xml',
        'data/translated.xml',
        'data/cron.xml'
]
}
