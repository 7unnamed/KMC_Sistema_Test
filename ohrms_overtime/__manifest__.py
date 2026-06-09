# -*- coding: utf-8 -*-
{
    'name': 'Horas Extras MOSEL',
    'version': '20230815',
    'depends': [
        'hr', 'hr_contract', 'hr_attendance', 'hr_holidays', 'project', 'hr_payroll_community'
    ],
    'external_dependencies': {
        'python': ['pandas'],
    },
    'data': [
        'data/data.xml',
        'views/overtime_request_view.xml',
        'views/overtime_type.xml',
        'views/hr_contract.xml',
        'views/hr_payslip.xml',
        'security/ir.model.access.csv',

    ],
    'demo': ['data/hr_overtime_demo.xml'],
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
