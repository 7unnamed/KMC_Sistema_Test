# -*- coding: utf-8 -*-
{
    'name': "Respaldo Base de datos",
    'version': '14',
    'summary': 'Genera respaldo de base de datos',
    'description': 'Este modulo genera respaldo de base de datos en diferente destinos internos y externos',
    'author': "Roberto Guerra",
    'category': 'Tools',
    'depends': ['base', 'mail', 'google_drive'],
    'data': [
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/job_backup_views.xml',
        'wizard/dropbox_auth_code_views.xml'
    ],
    'external_dependencies': {
        'python': ['dropbox', 'pyncclient', 'boto3', 'nextcloud-api-wrapper', 'paramiko']
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
