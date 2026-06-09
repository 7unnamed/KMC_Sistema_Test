{
	'name': 'Brain Consulting - Compensación Facturas',
	'version': "1.0.0",
	'author': 'Mayra Mendoza - mayrasthepany@gmail.com',
	'website':'',
	'category':'',
	'depends':['account','stock', 'l10n_pe_edi_picking', 'sale'],
	'description':'''
		Modulo Compensación Facturas
		''',
	'data':[
		'wizard/compensacion_factura_views.xml',
		'security/ir.model.access.csv',
	],
	'installable': True,
    'auto_install': False,
}