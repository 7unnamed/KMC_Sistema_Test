# -*- coding: utf-8 -*-
{
    'name' : 'Nuevos Catalogos',
    'version' : '14.0.2',
    'author' : 'Roberto Guerra',
    'category' : 'Accounting & Finance',
    'summary': 'Datos de Tablas para la factura electronica.',
    'description' : """Catalogo 01 """,
    'depends' : [
        'base',
        'account',
        'l10n_pe',
        'l10n_pe_edi_catalog',
    ],
    'data': [
        'data/catalog_data.xml',
        'views/catalog_views.xml',
        'security/ir.model.access.csv',   
    ],

    'installable': True,
    'auto_install': False,
    "sequence": 2,
}

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
