{
	'name': 'Brain Consulting - PLE_Libros_Base',
	'version': "1.0.2",
	'author': 'Mayra Mendoza - mayrasthepany@gmail.com',
	'website':'',
	'category':'',
	'depends':['account','brainconsulting_report_formats'],
	'description':'''
		Modulo de reportes.
			> Base
		''',
	'data':[
		'security/group_users.xml',
		'security/ir.model.access.csv',
		'views/ple_base_view.xml',
		'views/res_country_view.xml',

	],
	'installable': True,
    'auto_install': False,
}