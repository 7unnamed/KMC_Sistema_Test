{
    'name': 'Guia de Remision Transportista',
    'version': '14.0',
    'author': 'Mayra Mendoza - mayrasthepany@gmail.com' ,
    'summary': 'Guia de Remision Remitente con Nubefact',
    'depends': ['account','stock', 'l10n_pe_edi_odoofact','l10n_latam_base','l10n_pe_edi_picking'],
    'data': [
        'views/grt_views.xml',
        'security/ir.model.access.csv',
        'data/secuencia.xml',

    ],
    'installable': True,
    'application': False,
}