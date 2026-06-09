# -*- coding: utf-8 -*-

from odoo import api, fields, models


class ProductCategory(models.Model):
    _inherit = 'product.category'

    depreciacion = fields.Boolean(string='Calcular depreciación')
