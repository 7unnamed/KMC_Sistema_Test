# -*- coding: utf-8 -*-

from odoo import fields, models, api


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    def _compute_standard_price(self):
        for record in self:
            order_line_ids = self.env['purchase.order.line'].search([
                ('product_id', '=', record.product_id.id),
                ('order_id.state', 'in', ['done', 'purchase']),
            ], order='id desc')
            if order_line_ids:
                standard_price = order_line_ids[0].price_unit
            else:
                standard_price = 0
            record.standard_price = standard_price

    @api.depends('product_standard_price', 'qty_done')
    def compute_mosel_sub_total(self):
        for record in self:
            record.mosel_sub_total = record.product_standard_price * record.qty_done

    picking_type_id = fields.Many2one(
        related='picking_id.picking_type_id',
        string='Tipo de operación',
        store=True,
    )
    date_done = fields.Datetime(
        related='picking_id.date_done',
        string='Fecha efectiva',
        store=True,
    )
    budget_post_id = fields.Many2one(
        related='move_id.budget_post_id',
        string='Partida',
        store=True,
    )
    partner_id = fields.Many2one(
        related='picking_id.partner_id',
        string='Cliente',
        store=True,
    )
    solicitante_oc = fields.Many2one(
        related='picking_id.solicitante_oc',
        string='Aprobado por',
        store=True,
    )
    solicitante = fields.Many2one(
        related='picking_id.solicitante',
        string='Solicitado por',
        store=True,
    )
    aprobado_por = fields.Many2one(
        related='picking_id.aprobado_por',
        string='Solicitante',
        store=True,
    )
    categ_id = fields.Many2one(
        related='product_id.categ_id',
        string='Categoría de producto',
    )
    standard_price = fields.Float(
        string='Costo',
        compute='_compute_standard_price',
    )
    mosel_note = fields.Text(
        related='picking_id.note',
        string='Nota',
        store=True,
    )
    logistica_categ_id = fields.Many2one(
        related='product_id.logistica_categ_id',
        string='Categoría logística',
    )
    mosel_descripcion = fields.Text(
        string='Descripción',
        related='move_id.description_picking',
    )
    # si pide cambiarlo por el precio de costo de la orden de compra, eso esta en la variable standard_price
    product_standard_price = fields.Float(
        related='product_id.standard_price',
        string='Costo',
    )
    mosel_sub_total = fields.Float(
        string='Sub Total',
        compute='compute_mosel_sub_total',
    )

    def _cron_move_line_cuenta_analitica(self):
        stock_move_line_ids = self.search([
            ('analytic_account_id', '=', False),
            ('move_id', '!=', False),
            ('move_id.analytic_account_id', '!=', False),
        ])
        for stock_move_line_id in stock_move_line_ids:
            stock_move_line_id.analytic_account_id = stock_move_line_id.move_id.analytic_account_id
