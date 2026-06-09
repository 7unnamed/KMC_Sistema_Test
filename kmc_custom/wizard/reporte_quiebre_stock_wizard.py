# -*- coding: utf-8 -*-

from odoo import fields, models


class ReporteQuiebreStockWizard(models.TransientModel):
    _name = "reporte.quiebre.stock.wizard"
    _description = 'Reporte quiebre stock'

    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Producto',
    )
    cod_kmc = fields.Char(
        related='product_id.cod_kmc',
        string='Código KMC',
    )
    marca_id = fields.Many2one(
        related='product_id.marca_id',
        string='Marca',
    )
    categ_id = fields.Many2one(
        related='product_id.categ_id',
        string='Categoría',
    )
    uom_id = fields.Many2one(
        related='product_id.uom_id',
        string='Unidad de medida',
    )
    stock = fields.Float(string='Stock')
    despacho_prom = fields.Float(string='Despacho promedio')
    estado = fields.Selection(selection=[
        ('prox_quiebre', 'Próximo a quiebre'),
        ('quiebre', 'Quiebre'),
    ], string='Estado')
    wizard_id = fields.Many2one(
        comodel_name='filtro.quiebre.stock.wizard',
        string='Filtro wizard',
    )
