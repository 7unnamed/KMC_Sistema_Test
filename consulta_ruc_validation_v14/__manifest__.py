# -*- coding: utf-8 -*-
{
    'name' : 'Consulta RUC y DNI / 2021',
    'version' : '14.0',
    'author': "Roberto Guerra",
    'category' : 'Generic Modules/Base',
    'summary': 'Valida RUC del padron de SUNAT.',
    'depends' : ['account'],
    'data': [
        'views/res_partner_view.xml',
    ],
    'qweb' : [

    ],
    'installable': True,
    'auto_install': False,
    'application': True,
    "sequence": 1,
}
