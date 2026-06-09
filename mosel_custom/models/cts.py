# -*- coding: utf-8 -*-

from odoo import api, models, fields


class Cts(models.Model):
    _inherit = "cts"

    def obtener_tipo_cambio(self):
        currency_usd_id = self.env.ref('base.USD')
        return self.env['res.currency.rate'].search([
            ('currency_id', '=', currency_usd_id.id),
            ('name', '=', self.fecha_cambio),
        ]).cambio_compra
