# -*- coding: utf-8 -*-

from odoo import api, models, fields


class KMCFacturaHistorica(models.Model):
    _name = 'kmc.factura.historica'

    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente',
    )
    comprobante = fields.Char(string='Comprobante')
    fecha = fields.Date(string='Fecha')
    fecha_vencimiento = fields.Date(string='Fecha vencimiento')
    saldo = fields.Float(string='Saldo')
