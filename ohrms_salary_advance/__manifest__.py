# -*- coding: utf-8 -*-
{
    'name': 'Adelanto de Salario',
    'version': '20230815',
    'summary': 'Adelanto de Salario',
    'depends': [
        'hr_payroll_community',
        'hr',
        'account',
        'hr_contract',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/salary_structure.xml',
        'data/data.xml',
        'views/salary_advance.xml',
        'wizzard/salary_advance_wizard_view.xml',
        'views/hr_payroll_views.xml',
    ],
    'license': 'AGPL-3',
}

