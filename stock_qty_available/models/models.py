# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)


class stock_on_hand(models.Model):
    _inherit = 'stock.move'
    
    qty_available = fields.Float(string='Stock Disponible', compute='_trae_cantidad_disponible')
    qty_available_destino = fields.Float(string='Stock Disponible', compute='_trae_cantidad_disponible_destino')  

    @api.depends('product_id')
    def _trae_cantidad_disponible(self):
        try:
            qty_line_obj = self.env['stock.quant']
            for rec in self:       
                qty_available_obj = qty_line_obj.search([['product_id','=',rec.product_id.id],['location_id','=',rec.location_id.id]])
                if qty_available_obj.available_quantity > 0:
                    rec.qty_available = qty_available_obj.available_quantity
                else:
                    rec.qty_available = 0
        except Exception as e:
            raise UserError(e)

    
    @api.depends('product_id')
    def _trae_cantidad_disponible_destino(self):
        try:
            qty_line_obj = self.env['stock.quant']
            for rec in self:       
                qty_available_obj = qty_line_obj.search([['product_id','=',rec.product_id.id],['location_dest_id','=',rec.location_id.id]])
                if qty_available_obj.available_quantity > 0:
                    rec.qty_available_destino = qty_available_obj.available_quantity
                else:
                    rec.qty_available_destino = 0
        except Exception as e:
           raise UserError(e)      
    

