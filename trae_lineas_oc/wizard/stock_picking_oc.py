# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, datetime, time
from dateutil.relativedelta import relativedelta

class CreatePickingWizard(models.TransientModel):
    _name = 'stock.picking.po'
    
    order_id = fields.Many2one('purchase.order', string='Order')
    

    def create_picking(self):
        for rec in self:
            order = rec.order_id
            picking_type_id = order.picking_type_id.id
            location_id = order.partner_id.property_stock_supplier.id
            location_dest_id = order.picking_type_id.default_location_dest_id.id
        
        picking_vals = {
            'partner_id': order.partner_id.id,
            'picking_type_id': picking_type_id,
            'location_id': location_id,
            'location_dest_id': location_dest_id,
            'origin': order.name,
            'move_lines': []
        }
        
        for line in order.order_line:
            move_vals = {
                'name': line.name,
                'product_id': line.product_id.id,
                'product_uom_qty': line.product_qty,
                'product_uom': line.product_uom.id,
                'location_id': location_id,
                'location_dest_id': location_dest_id,
            }
            picking_vals['move_lines'].append((0, 0, move_vals))
        
        picking = self.env['stock.picking'].create(picking_vals)
        return {
            'name': 'Picking',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'res_id': picking.id,
            'type': 'ir.actions.act_window',
            'target': 'current',
        }