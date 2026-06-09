# -*- coding:utf-8 -*-

{
    'name': 'Kardex Valorizado',
    'version': '20230901',
    'category': 'Inventory/Inventory',
    'author': 'Eduardo Velaochaga',
    'website': 'www.gomarketerp.com.pe',
    'license': 'AGPL-3',
    'depends': [
        'sale_management',
        'sale_stock',
        'purchase_stock',
        'stock_account',
        'purchase_analytic_global',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/stock_views.xml',
        'wizard/kardex_valorizado_wizard_views.xml',
        'views/stock_valuation_layer_views.xml',
    ],
}
