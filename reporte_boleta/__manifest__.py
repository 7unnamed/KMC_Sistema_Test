{
    'name': 'Reporte boleta',
    'version': '20230802',
    'category': 'Hr',
    'sequence': 14,
    'author': 'Eduardo Velaochaga',
    'website': 'www.gomarketerp.com.pe',
    'license': 'AGPL-3',
    'depends': [
        "hr_payroll_community",
        "dev_employee_number",
        'informacion_parientes',
    ],
    'data': [
        'data/mail_template_data.xml',
        'views/report_boleta_de_pago_template.xml',
        'views/hr_payslip_views.xml',
        'views/hr_payslip_run_views.xml',
    ],
}
