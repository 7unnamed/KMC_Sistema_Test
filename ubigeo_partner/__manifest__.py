{
    'name': 'Ubigeo Partner',
    'version': '14.0',
    'summary': 'M�dulo para gestionar Ubigeo en contactos',
    'category': 'Contacts',
    'author': 'Roberto Guerra',
    'depends': ['base',"contacts"],
    'data': [
        'security/ir.model.access.csv',
        'views/ubigeo_partner_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
