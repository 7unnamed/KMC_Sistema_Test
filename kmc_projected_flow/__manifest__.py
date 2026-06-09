{
    'name': 'KMC Flujo de Caja Proyectado',
    'version': '1.0',
    'summary': 'Módulo para la proyección del flujo de caja',
    'author': 'Tu Nombre',
    'category': 'Accounting',
    'depends': ['account', 'hr_payroll_community'],
    'data': [
        'security/ir.model.access.csv',
        'views/projected_flow_views.xml',
        'views/account_account.xml',
        'views/account_move_line.xml',
        'wizard/projected_flow_wizard.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}