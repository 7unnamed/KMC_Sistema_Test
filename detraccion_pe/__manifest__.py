# -*- coding: utf-8 -*-
{
    'name': "Detracción GoMarket ERP",

    'summary': """
        Detracción v14.0
        """,
    'author': "Roberto Guerra",
    'category': 'Sales Management',
    'version': '20230823',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'account',
        'l10n_pe_currency',
    ],
    'data': [
        'views/detracion_invoice_supplier_form.xml',
        'views/detraccion_report.xml'
    ],
}
