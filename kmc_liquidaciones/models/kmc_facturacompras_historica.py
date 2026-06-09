# -*- coding: utf-8 -*-

from odoo import api, models, fields


class KMCFacturaComprasHistorica(models.Model):
    _name = 'kmc.facturacompras.historica'

    fecha = fields.Date(string='Fecha')
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Proveedor',
    )
    comprobante = fields.Char(string='Comprobante')
    saldo = fields.Float(string='Importe')
    factura_modificada = fields.Char(string='Fact.Modif.')
    descripcion = fields.Char(string='Descripción')
