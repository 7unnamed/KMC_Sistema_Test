# -*- coding: utf-8 -*-

{
    'name': "Detalle de Ventas Excel",
    'summary': "Reporte descargable en excel de ventas detalladas",
    'description': "Reporte descargable en excel: agregar una columna “Fecha de facturación” Los filtros del reporte serán:Fecha desde – hasta,Marca,Familia,Proveedor,Cliente,Categoría",
    'author': "Roberto Guerra",
    'website': 'www.gomarketerp.com.pe',
    'license': "AGPL-3",
    'category': 'Accounting/Accounting',
    'version': '14.0',
    'depends': [
        'account',
        'sale','kmc_custom'
    ],
    'data': [
        'security/ir.model.access.csv',
        'wizard/details_sale_order_wizard.xml',
        'views/sale_order_views.xml'
    ],
}
