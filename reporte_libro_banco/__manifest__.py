{
    'name': 'Reporte Libro Banco',
    'version': '14',
    'category': 'Account',
    'sequence': 14,
    'author': 'Roberto Guerra',
    'website': 'www.gomarketerp.com.pe',
    'license': 'AGPL-3',
    'images': [
    ],
    'depends': [
        "purchase","sale","account","l10n_pe_currency","detraccion_pe",
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/reporte_libro_banco.xml'
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
