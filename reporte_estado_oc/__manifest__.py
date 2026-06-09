{
    'name': 'Reporte estado OC',
    'version': '14',
    'category': 'Purchase',
    'sequence': 14,
    'author': 'Roberto Guerra',
    'website': 'www.gomarketerp.com.pe',
    'license': 'AGPL-3',
    'images': [
    ],
    'depends': [
        "purchase",
        "account",
        "l10n_pe_currency",
        "detraccion_pe",
        'mosel_custom',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/reporte_estado_oc.xml'
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
