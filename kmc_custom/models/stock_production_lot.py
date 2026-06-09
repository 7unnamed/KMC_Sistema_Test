# -*- coding: utf-8 -*-

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api


class StockProductionLot(models.Model):
    _inherit = 'stock.production.lot'

    def _compute_dif_alerta(self):
        for record in self:
            if record.alert_date:
                r = relativedelta(record.alert_date, fields.Date.today())
                record.dif_alerta = r.days + (r.months * 30)
            else:
                record.dif_alerta = 0

    cod_kmc = fields.Char(
        string='Código KMC',
        related='product_id.cod_kmc',
    )
    categ_id = fields.Many2one(
        related='product_id.categ_id',
        string='Categoría',
    )
    marca_id = fields.Many2one(
        related='product_id.marca_id',
        string='Marca',
    )
    dif_alerta = fields.Integer(
        string='Días de alerta',
        compute='_compute_dif_alerta',
    )
