# -*- coding: utf-8 -*-

{
    'name': 'Periodo Vacacionales',
    'version': '20230817',
    'category': 'Generic Modules/Human Resources',
    'depends': ['hr', 'hr_payroll_community'],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_vacaciones_acumuladas.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'AGPL-3',
}