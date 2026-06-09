# -*- coding:utf-8 -*-
{
    'name': 'Factura de Proveedores Historicas KMC',
    'version': '14',
    'category': 'KMC',
    'author': 'Roberto Guerra',
    'website': 'www.gomarketerp.com.pe',
    'license': 'AGPL-3',
    'depends': ['kmc_custom',
                ],
    "data": [
        "security/ir.model.access.csv",
        "views/kmc_factura_compras_historica_views.xml",
        "wizard/wizard_cargar_kmc_facturacompras_historica_views.xml",

    ],
    'qweb': [
        'static/src/xml/base_import.xml',
    ],
}
