{
	'name': 'Brain Consulting - Libro de Inventario Permanente Valorizado',
	'version': "1.0.0",
	'author': 'Mayra Mendoza - mayrasthepany@gmail.com',
	'website':'',
	'category':'',
	'depends':['account','stock', 'l10n_pe_edi_picking', 'kmc_custom'],
	'description':'''
		Modulo Libro de Inventario Permanente Valorizado
		''',
	'data':[
		'wizard/libro_inventario_valorizado_wizard.xml',
		'security/ir.model.access.csv',

	],
	'installable': True,
    'auto_install': False,
}