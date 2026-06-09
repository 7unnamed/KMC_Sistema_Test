{
    'name': "Reportes de proyecto y estado de proyecto en formato excel",
    'author': "Roberto Guerra",
    'sequence': 101,
    'category': 'Project',
    'version': '14.0.1',
    'license': 'AGPL-3',
    'depends': ['project', 'report_xlsx','l10n_pe_currency'],
    'data': [
        "report/project_xlsx_view.xml",
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
