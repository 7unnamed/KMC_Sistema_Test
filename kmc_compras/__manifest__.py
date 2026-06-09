# -*- coding: utf-8 -*-
{
    'name': "Kmc Compras Excel",
    'summary': "Reporte Compras",
    'description': "Carga de compras historicas",
    'author': "Roberto Guerra",
    'website': 'www.gomarketerp.com.pe',
    'license': "AGPL-3",
    'category': 'Accounting/Accounting',
    'version': '14.0',
    'depends': [
        'account','purchase', 'kmc_custom'
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/kmc_compra_historica_views.xml',
        'wizard/wizard_cargar_kmc_compra_historica_views.xml'
    ],
}
