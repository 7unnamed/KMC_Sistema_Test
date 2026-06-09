# -*- coding: utf-8 -*-
{
    'name': 'Project Report XLS',
    'version': '14',
    "category": "Project",
    'author': 'Cybrosys Techno Solutions',
    'summary': """Exportar Excel""",
    'depends': ['base', 'project'],
    'license': 'AGPL-3',
    'data': ['security/ir.model.access.csv',
             'views/action_manager.xml',
             'wizard/project_report_wizard_view.xml',
             #'report/project_report_pdf_view.xml',
             'views/project_report_button.xml',
             #'views/project_report.xml'
             ],
    'installable': True,
    'auto_install': False,
}
