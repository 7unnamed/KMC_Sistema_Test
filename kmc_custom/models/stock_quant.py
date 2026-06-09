# -*- coding: utf-8 -*-

from odoo import api, fields, models


class StockQuant(models.Model):
    _inherit = 'stock.quant'

    expiration_date = fields.Datetime(
        related='lot_id.expiration_date',
        string='Fecha de vencimiento',
    )
    categ_id = fields.Many2one(
        related='product_id.categ_id',
        string='Categoría',
    )
    marca_id = fields.Many2one(
        related='product_id.marca_id',
        string='Marca',
    )