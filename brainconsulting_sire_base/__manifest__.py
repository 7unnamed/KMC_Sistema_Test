{
	'name': 'SUNAT SIRE BASE',
	'version': "1.0.1",
	'author': 'Mayra Mendoza',
	'website':'',
	'category':'',
	'depends':['account','brainconsulting_report_formats'],
	'description':'''
		Modulo Base SIRE SUNAT.
		> 
		''',
	'data':[
		'security/ir.model.access.csv',
		'views/sire_base_view.xml',
		'views/res_company_view.xml',

	],
	'installable': True,
    'auto_install': False,
}