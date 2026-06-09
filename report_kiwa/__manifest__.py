{
    'name': 'Report Kiwa',
    'version': '14.0',
    'summary': 'Wizard para generar reportes en Excel',
    'category': 'Reporting',
    'author': 'Roberto Guerra',
    'depends': ['base', 'sale',"stock","l10n_pe_edi_picking"],
    'data': [
        'security/ir.model.access.csv',
        'views/kiwa_report_wizard_views.xml',
    ],
    'installable': True,
    'application': False,
}
