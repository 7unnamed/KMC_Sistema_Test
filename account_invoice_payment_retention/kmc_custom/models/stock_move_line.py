# -*- coding: utf-8 -*-

from odoo import fields, models, api


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    @api.depends('standard_price', 'qty_done')
    def _compute_costo_total(self):
        for record in self:
            record.costo_total = record.standard_price * record.qty_done

    @api.depends('picking_id', 'product_id', 'qty_done')
    def _compute_movimiento_stock_line(self):
        for record in self:
            cliente_kmc_id = False
            qty_done_kmc = record.qty_done
            if record.picking_code == 'outgoing':
                cliente_kmc_id = record.picking_id.partner_id
                qty_done_kmc = -record.qty_done
            elif not record.picking_code:
                if record.location_dest_id.name == 'Inventory adjustment':
                    qty_done_kmc = -record.qty_done
            record.cliente_kmc_id = cliente_kmc_id
            record.qty_done_kmc = qty_done_kmc

    categ_id = fields.Many2one(
        related='product_id.categ_id',
        string='Categoría',
    )
    marca_id = fields.Many2one(
        related='product_id.marca_id',
        string='Marca',
    )
    l10n_pe_edi_picking_carrier_license_plate = fields.Char(
        related='picking_id.l10n_pe_edi_picking_carrier_license_plate',
        string='Placa',
    )
    partner_id = fields.Many2one(
        related='picking_id.partner_id',
        string='Cliente',
    )
    standard_price = fields.Float(
        related='product_id.standard_price',
        string='Costo',
    )
    costo_total = fields.Float(
        compute='_compute_costo_total',
        string='Costo Total',
    )
    cliente_kmc_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente',
        compute='_compute_movimiento_stock_line'
    )
    qty_done_kmc = fields.Float(
        string='Cantidad hecha',
        digits='Product Unit of Measure',
        compute='_compute_movimiento_stock_line',
        store=True,
    )
