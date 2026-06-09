{
    'name': 'Programación de Pago',
    'version': '20230824',
    'category': 'Purchase',
    'sequence': 14,
    'author': 'Roberto Guerra',
    'website': 'www.gomarketerp.com.pe',
    'license': 'AGPL-3',
    'images': [
    ],
    'depends': [
        "purchase","account","l10n_pe_currency","detraccion_pe",
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/programacion_pago_views.xml',
        'views/account_move_views.xml',
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
