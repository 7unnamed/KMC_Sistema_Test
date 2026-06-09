# -*- coding: utf-8 -*-

{
    'name' : 'Tipo de cambio Peru',
    'version' : '1.0',
    'author' : 'OPeru',
    'category' : 'Generic Modules/Base',
    'summary': 'Permite ingresar tipo de cambio en formato peruano.',
    'license': 'AGPL-3',
    'contributors': [
        'Leonidas Pezo <leonidas@operu.pe>',
    ],
    'description' : """
Registro de tpo de cambio
-----------------------

Registra el tipo de cambio al estilo peruano:

ANTES:
 S/. 1 = S/. 1
   $ 1 = S/. 0.30769

AHORA
 S/. 1 = S/. 1
   $ 1 = S/. 3.25

    """,
    'website': 'http://www.operu.pe/contabilidad',
    'depends' : ['account','l10n_pe_edi_odoofact'],
    'data': [
        'views/res_currency_view.xml',
        'data/res_currency_data.xml',
        'data/ir_cron_data.xml',
    ],
    'qweb' : [

    ],
    'demo': [
        #'demo/account_demo.xml',
    ],
    'test': [
        #'test/account_test_users.yml',
    ],
    'images': [
        'static/description/banner.png',
    ],
    'installable': True,
    'auto_install': False,
    "sequence": 2,
}

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
