# -*- coding: utf-8 -*-
{
    'name': 'Renta de Quinta Categoría',
    'version': '20230815.1',
    'category': 'Human Resources',
    'author': 'Roberto Guerra',
    'website': 'https://www.gomarketerp.com',
    'depends': [
        'hr_payroll_community',
        'year_peru',
        'informacion_parientes',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/renta_quinta_categoria_views.xml',
        'wizard/renta_quinta_categoria_wizard.xml',
        'views/renta_quinta_cuadro_views.xml',
        'views/renta_quinta_menus.xml',
        'views/salary_rule_views.xml',
        'views/hr_employee_views.xml',
    ],
}
