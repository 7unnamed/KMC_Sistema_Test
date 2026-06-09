# -*- encoding: utf-8 -*-

{
    'name': "Accounting xls Reports",

    'summary': """Profit Loss, Balance Sheet Excel Report""",

    'description': """
        Profit Loss, Balance Sheet Excel Report
    """,
    'website': '',
    'author' : 'Simple Apps',

    'category': 'Accounting',
    'version': '14.0',

    'depends': ['base',
        'account',
        'report_xlsx',
        'web',
        'accounting_pdf_reports',
     ],

    'data': [
        'wizard/account_report_financial_view.xml',
        'views/report_view.xml',
    ],
    'demo': [
    ],
}

