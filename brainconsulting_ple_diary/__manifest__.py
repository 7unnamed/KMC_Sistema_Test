{
	'name': 'Brain Consulting - PLE-Diario-Mayor-Simplificado',
	'version': "1.0.0",
	'author': 'Mayra Mendoza - mayrasthepany@gmail.com',
	'website':'',
	'category':'',
	'depends':['account','brainconsulting_ple_base'],
	'description':'''
		Modulo de reportes PLE-Diario-Mayor-Simplificado.
			> Libro PLE-Diario-Mayor-Simplificado
		''',
	'data':[
		'security/group_users.xml',
		'security/ir.model.access.csv',
		'views/ple_diary_view.xml',
		'views/ple_diary_line_view.xml',

		'data/report_paperformat.xml',
		'report/report.xml',
		'report/templates_a4_new.xml',
		'report/templates_a4_simplificado.xml',
		'report/templates_a4_ledger.xml',
	],
	'installable': True,
    'auto_install': False,
}