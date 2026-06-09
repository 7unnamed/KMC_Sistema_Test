{
    'name': "Enviar Email Pagos",
    'summary': "Se debe enviar un correo al proveedor de manera automatica.",
    'description': "al momento de conciliar un pago se debe enviar un correo al proveedor de manera automatica.",
    'version': "1.2",
    'category': "Accounting/Accounting",
    'author': "Roberto Guerra", 
    'license': 'LGPL-3',
    'depends': [
        'account'
    ],
    'data': [
        'data/email.xml',
        'views/res_config.xml',
    ],
    'images': ['images/notify-mail.png'],
    'application': False,
    'installable': True,
}
