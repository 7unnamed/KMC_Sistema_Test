# -*- coding: utf-8 -*-

from odoo import fields, models, api


class ReporteMercaderiaRetornadaWizard(models.TransientModel):
    _name = "reporte.mercaderia.retornada.wizard"
    _description = 'Reporte mercaderia retornada'

    @api.depends('product_id')
    def _compute_proveedor_id(self):
        for record in self:
            proveedor_ids = record.product_id.seller_ids.name
            record.proveedor_id = proveedor_ids[0] if proveedor_ids else False

    fecha = fields.Datetime(string='Fecha')
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente',
    )
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Producto',
    )
    cantidad = fields.Float(string='Cantidad')
    precio_unitario = fields.Monetary(string='Precio unitario')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.company.currency_id,
    )
    total = fields.Monetary(string='Total')
    motivo = fields.Char(string='Motivo')
    wizard_id = fields.Many2one(
        comodel_name='filtro.mercaderia.retornada.wizard',
        string='Filtro wizard',
    )

    marca_id = fields.Many2one(
        related='product_id.marca_id',
        string='Marca'
    )
    proveedor_id = fields.Many2one(
        comodel_name='res.partner',
        compute='_compute_proveedor_id',
        string='Proveedor',
        store=True,
    )
    familia_id = fields.Many2one(
        related='product_id.familia_id',
        string='Familia'
    )
    sub_familia_id = fields.Many2one(
        related='product_id.sub_familia_id',
        string='Sub Familia'
    )
    cod_kmc = fields.Char(
        related='product_id.cod_kmc',
        string='Código KMC'
    )
    ean13 = fields.Char(
        related='product_id.ean13',
        string='EAN 13'
    )
    category_id = fields.Many2many(
        related='partner_id.category_id',
        string='Categorías de cliente'
    )