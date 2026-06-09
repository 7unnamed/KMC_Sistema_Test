# -*- coding: utf-8 -*-
{
    'name': "Operaciones de Gerencia",
    'summary': """Lista Operaciones Gerencia""",
    'description': """Resumen reportes de todas las operaciones del ERP""",
    'author': "Roberto Guerra",
    'website': "http://www.gomarketerp.com",
    'category': 'Generic Modules',
    'version': '14',
    'installable': True,
    'application': True,
    'depends': ['base', 'account','payment_analytic'],
    'data': [
        'security/security.xml',
        'views/aprobacion_gerencia.xml',
        'views/aprobacion_views.xml',
    ]
}