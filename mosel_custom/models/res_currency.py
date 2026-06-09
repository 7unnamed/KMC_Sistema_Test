# -*- coding: utf-8 -*-

from odoo import api, fields, models


class CurrencyRate(models.Model):
    _inherit = "res.currency.rate"

    cambio_compra = fields.Float(
        string='TC Compra',
        digits=(12, 3),
    )