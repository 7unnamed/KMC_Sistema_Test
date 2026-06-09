# -*- coding: utf-8 -*-
{
    'name': 'Préstamos',
    'version': '20230817',
    'summary': 'Préstamos',
    'depends': [
        'base',
        'hr_payroll_community',
        'hr',
        'account',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/hr_loan_seq.xml',
        'data/salary_rule_loan.xml',
        'views/hr_loan.xml',
        'views/hr_payroll.xml',
        'views/hr_payroll_views.xml',
    ],
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
