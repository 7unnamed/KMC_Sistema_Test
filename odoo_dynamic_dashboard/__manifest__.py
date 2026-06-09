# -*- coding: utf-8 -*-
{
    'name': "Odoo Dynamic Dashboard",
    'version': '14.0.1.0.0',
    'category': 'Extra Tools',
    'summary': """Create Configurable Dashboards Easily""",
    'description': """Create Configurable Dashboard Dynamically to get the information that are relevant to your business, department, or a specific process or need, Dynamic Dashboard, Dashboard, Dashboard Odoo""",
    'depends': ['base', 'web'],
    'data': [
        'views/dashboard_view.xml',
        'views/dynamic_block_view.xml',
        'views/dashboard_menu_view.xml',
        'security/ir.model.access.csv',
    ],
    'images': ['static/description/banner.png'],
    'qweb': ['static/src/xml/dynamic_dashboard_template.xml'],
    'license': "AGPL-3",
    'installable': True,
    'auto_install': False,
    'application': False,
}
