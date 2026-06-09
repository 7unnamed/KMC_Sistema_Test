{
    'name': 'Producto Sequencia',
    'version': '13.0.1.0.1',
    'author': "Roberto Guerra",
    'license': 'AGPL-3',
    'category': 'Product',
    'depends': [
        'product',
    ],
    'data': [
        'data/product_sequence.xml',
        'views/product_category.xml',
    ],
    'pre_init_hook': 'pre_init_hook',
    'installable': True,
}
