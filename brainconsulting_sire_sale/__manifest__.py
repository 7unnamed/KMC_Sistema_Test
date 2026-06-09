{
	'name': 'SIRE SUNAT RVIE-VENTAS',
	'summary': 'SIRE SUNAT VENTAS Perú',
	'version': "1.0",
	'author': 'Mayra Mendoza',
	'website':'',
	'category':'',
	'depends':['base','account','brainconsulting_sire_base'],
	'description':'''
		Modulo SIRE SUNAT VENTAS
	''',
	'data':[
		'security/ir.model.access.csv',
		'views/sire_sale_view.xml',
	],
	'installable': True,
    'auto_install': False,
}