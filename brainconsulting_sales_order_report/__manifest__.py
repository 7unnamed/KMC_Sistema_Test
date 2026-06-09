# -*- coding: utf-8 -*-
{
    'name': "Personalizaciones Brainconsulting Reportes Ventas",
    'summary': "Personalizaciones  Reportes Ventas",
    'author': "Mayra Mendoza",
    'category': 'Brainconsulting',
    'version': '1',
    'license': 'GPL-3',
    'depends': [
        'sale',
        'stock',
        'purchase',
    ],
    'data': [
        'security/ir.model.access.csv',
        # 'views/sale_cost_views.xml',
        'wizard/sale_cost_report_wizard.xml',
    ],
}
