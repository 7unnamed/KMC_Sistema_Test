# -*- coding: utf-8 -*-
{
    'name': "Informacion Colaborador",
    'summary': "Datos Colaborador",
    'author': "Roberto Guerra",
    'category': 'Human Resources',
    'version': '20230815',
    'license': 'GPL-3',
    'depends': [
        'hr',
        'l10n_pe',
        'hr_payroll_community',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/hr_relation_data.xml',
        'views/hr_views.xml',
    ],
    'installable': True,
    'application': True,
}
