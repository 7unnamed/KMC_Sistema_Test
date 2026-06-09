{
	'name': 'SIRE SUNAT RCE COMPRAS',
	'summary': 'SIRE SUNAT RCE COMPRAS PERÚ',
	'version': "1.1.0",
	'author': 'Mayra Mendoza',
	'website':'',
	'category':'',
	'depends':['base','account','brainconsulting_sire_base'],
	'description':'''
		Modulo SIRE SUNAT RCE COMPRAS
	''',
	'data':[
		'security/ir.model.access.csv',
		'views/sire_purchase_view.xml',
	],
	'installable': True,
    'auto_install': False,
}