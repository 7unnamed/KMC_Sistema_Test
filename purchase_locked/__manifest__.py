{
    'name': 'Validación de Prepuesto desde Compras',
    'version': '20230823',
    'category': 'Project Management',
    'sequence': 14,
    'author': 'Roberto Guerra',
    'website': 'www.gomarketerp.com.pe',
    'license': 'AGPL-3',
    'images': [
    ],
    'depends': [
        'purchase',
        'project',
        'account',
        'l10n_pe_currency',
        'purchase_analytic_global',
    ],
    'data': [
        'views/purcharse_order_line.xml'
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
