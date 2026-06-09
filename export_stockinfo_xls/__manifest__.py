# -*- coding: utf-8 -*-

{
    'name': 'Generar Reporte Stock Excel',
    'version': '14',
    'category': 'Warehouse',
    'author': 'Roberto Guerra',
    'depends': [
                'base',
                'stock',
                'sale',
                'purchase',
                ],
    'data': [
            'views/wizard_view.xml',
            'views/action_manager.xml',
            'security/ir.model.access.csv',
            ],
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'auto_install': False,
}
