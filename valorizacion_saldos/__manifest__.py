{
    'name': 'Valorización de Saldos',
    'version': '14.0',
    'summary': 'Genera un reporte de valorización de saldos en Excel',
    'author': 'Roberto Guerra',
    'depends': ['stock', 'purchase','kmc_custom'],
    'data': [
        'security/ir.model.access.csv',
        'views/valorizacion_saldos_wizard_view.xml',
    ],
    'installable': True,
    'auto_install': False,
}