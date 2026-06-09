# -*- coding: utf-8 -*-
{
    'name': "Personalizaciones Brainconsulting base",
    'summary': "Personalizaciones Brainconsulting base",
    'author': "Eduardo Velaochaga",
    'category': 'Brainconsulting',
    'version': '20230821',
    'license': 'GPL-3',
    'depends': [
        'stock',
        'l10n_pe',
    ],
    'data': [
        'report/report_templates.xml',
        'security/ir.model.access.csv',
        'views/stock_move_views.xml',
        'views/stock_views.xml',
        'views/ano_views.xml',
    ],
}
