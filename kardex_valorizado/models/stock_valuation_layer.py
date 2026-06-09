# -*- coding: utf-8 -*-

from odoo import fields, models, api


class StockValuationLayer(models.Model):
    _inherit = 'stock.valuation.layer'

    costo_unitario = fields.Monetary(string='Costo unitario promedio')

    @api.model_create_multi
    def create(self, vals_list):
        res = super(StockValuationLayer, self).create(vals_list)
        for element in res:
            element.costo_unitario = element.product_id.standard_price
        return res
