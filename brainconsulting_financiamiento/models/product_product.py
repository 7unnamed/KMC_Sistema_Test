from odoo import models, fields

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    financing_product = fields.Boolean(string="Es un Producto de Financiamiento", default=False)
