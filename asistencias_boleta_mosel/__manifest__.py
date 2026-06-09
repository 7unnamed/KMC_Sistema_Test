{
    "name": "Asistencia en Boleta Mosel",
    "version": "20230817",
    'category': 'Human Resources',
    'summary': 'Display attendance in payslip',
    'depends': ['hr', 'hr_payroll_community', 'hr_attendance'],
    "sequence": 10,
    'data': [
        'views/hr_attendance.xml',
        # 'views/payslip.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}