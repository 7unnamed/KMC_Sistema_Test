from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    tipo_compra = fields.Selection([
        ('bienes','Bienes'),
        ('servicios','Servicios')
    ], string='Tipo de Compra', default='bienes')