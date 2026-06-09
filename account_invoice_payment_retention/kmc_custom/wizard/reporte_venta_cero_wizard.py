# -*- coding: utf-8 -*-

from odoo import fields, models


class ReporteVentaCeroWizard(models.TransientModel):
    _name = "reporte.venta.cero.wizard"
    _description = 'Reporte venta cero'

    fecha = fields.Datetime(string='Última fecha venta')
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Producto',
    )
    marca_id = fields.Many2one(
        related='product_id.marca_id',
        string='Marca',
    )
    cod_kmc = fields.Char(
        related='product_id.cod_kmc',
        string='Código',
    )
    cantidad = fields.Float(string='Cantidad última venta')
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente última venta',
    )
    wizard_id = fields.Many2one(
        comodel_name='filtro.venta.cero.wizard',
        string='Filtro wizard',
    )
