# -*- coding: utf-8 -*-

from odoo import fields, models, api
from odoo.exceptions import UserError


class StockQuant(models.Model):
    _inherit = 'stock.quant'

    logistica_categ_id = fields.Many2one(
        related='product_id.logistica_categ_id',
        string='Categoría logística',
    )

    def action_generar_despacho(self):
        warehouse_id = self[0].location_id.get_warehouse()
        picking_type_id = self.env['stock.picking.type'].search([
            ('warehouse_id', '=', warehouse_id.id),
            ('code', '=', 'outgoing')
        ], limit=1)
        move_ids_without_package = []
        for record in self:
            move_ids_without_package.append((0, 0, {
                'name': record.product_id.display_name,
                'product_id': record.product_id.id,
                'product_uom': record.product_id.uom_id.id,
                'location_id': picking_type_id.default_location_src_id.id,
                'location_dest_id': self.env.ref('stock.stock_location_customers').id,
            }))
        picking_id = self.env['stock.picking'].create({
            'company_id': self.env.company.id,
            'partner_id': self.env.company.partner_id.id,
            'outgoing': 'outgoing5',
            'picking_type_id': picking_type_id.id,
            'location_id': picking_type_id.default_location_src_id.id,
            'location_dest_id': self.env.ref('stock.stock_location_customers').id,
            'move_ids_without_package': move_ids_without_package,
        })
        # picking_id.action_confirm()
        return {
            'name': 'Despacho',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'res_id': picking_id.id,
            'type': 'ir.actions.act_window',
            'target': 'current',
        }

    def action_almacen_obra(self):
        warehouse_id = self[0].location_id.get_warehouse()
        picking_type_id = self.env['stock.picking.type'].search([
            ('warehouse_id', '=', warehouse_id.id),
            ('code', '=', 'internal')
        ], limit=1)
        move_ids_without_package = []
        for record in self:
            move_ids_without_package.append((0, 0, {
                'name': record.product_id.display_name,
                'product_id': record.product_id.id,
                'product_uom': record.product_id.uom_id.id,
                'location_id': picking_type_id.default_location_src_id.id,
                'location_dest_id': picking_type_id.default_location_dest_id.id,
            }))
        picking_id = self.env['stock.picking'].create({
            'company_id': self.env.company.id,
            'partner_id': self.env.company.partner_id.id,
            'internal': 'internal1',
            'picking_type_id': picking_type_id.id,
            'location_id': picking_type_id.default_location_src_id.id,
            'location_dest_id': picking_type_id.default_location_dest_id.id,
            'move_ids_without_package': move_ids_without_package,
        })
        # picking_id.action_confirm()
        return {
            'name': 'Despacho',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'res_id': picking_id.id,
            'type': 'ir.actions.act_window',
            'target': 'current',
        }

    def action_generar_devolucion(self):
        location_ids = self.location_id
        picking_ids = self.env['stock.picking']
        for location_id in location_ids:
            warehouse_id = location_id.get_warehouse()
            picking_type_id = self.env['stock.picking.type'].search([
                ('warehouse_id', '=', warehouse_id.id),
                ('code', '=', 'internal')
            ], limit=1)
            move_ids_without_package = []
            for record in self.filtered(lambda o: o.location_id == location_id):
                move_ids_without_package.append((0, 0, {
                    'name': record.product_id.display_name,
                    'product_id': record.product_id.id,
                    'product_uom': record.product_id.uom_id.id,
                    'location_id': location_id.id,
                    'location_dest_id': self.env.ref('stock.stock_location_stock').id,
                }))
            picking_id = self.env['stock.picking'].create({
                'company_id': self.env.company.id,
                'partner_id': self.env.company.partner_id.id,
                'internal': 'internal1',
                'picking_type_id': picking_type_id.id,
                'location_id': location_id.id,
                'location_dest_id': self.env.ref('stock.stock_location_stock').id,
                'move_ids_without_package': move_ids_without_package,
            })
            # picking_id.action_confirm()
            picking_ids |= picking_id
        return {
            'name': 'Devoluciones',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', picking_ids.ids)]
        }
