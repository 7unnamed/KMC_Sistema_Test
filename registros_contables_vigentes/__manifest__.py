{
    'name': 'Registros Contables Vigentes ',
    'version': '14',
    'category': 'Account',
    'sequence': 14,
    'author': 'Roberto Guerra',
    'website': 'www.gomarketerp.com.pe',
    'license': 'AGPL-3',
    'images': [
    ],
    'depends': [
        'account','report_xlsx'
    ],
    'data': [
        'views/registros_report_views.xml',
        'security/ir.model.access.csv',
       # 'report/registro_venta_14_1_xlsx.xml'
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
