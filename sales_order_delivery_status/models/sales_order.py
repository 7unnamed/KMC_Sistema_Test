# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from dateutil import relativedelta
from dateutil import tz
import pandas as pd
from odoo.exceptions import UserError, ValidationError
from odoo.addons.resource.models.resource import HOURS_PER_DAY
from datetime import datetime, timedelta
import pytz

class SalesOrder(models.Model):
    _inherit = 'sale.order'

    delivery_status = fields.Selection(selection=[
        ('nothing', 'Nada Despachado'), ('to_deliver', 'Por Despachar'),
        ('partial', 'Despacho Parcial'), ('delivered', 'Despachado'),
        ('processing', 'En proceso')
    ], string='Estado Despacho', compute='_compute_delivery_status', store=True,
        readonly=True, copy=False, default='nothing')

    dias_plazos  = fields.Float(string="Días Plazos", compute="_get_days"  ,store=True)


    @api.depends('state', 'order_line.qty_delivered')
    def _compute_delivery_status(self):
        for rec in self:
            pickings = self.env['stock.picking'].search([('sale_id', '=', rec.id)])
            orderlines = rec.mapped('order_line').filtered(lambda x:x.product_id.type != 'service')
            service_orderlines =  rec.mapped('order_line').filtered(lambda x:x.product_id.type == 'service')
            if not pickings and not service_orderlines:
                rec.delivery_status = 'nothing'
            elif all(o.qty_delivered == 0 for o in orderlines):
                rec.delivery_status = 'to_deliver'
            elif orderlines.filtered(lambda x: x.qty_delivered < x.product_uom_qty):
                rec.delivery_status = 'partial'
            elif all(o.qty_delivered == o.product_uom_qty for o in orderlines):
                rec.delivery_status = 'delivered'
            elif any(p.state in ('waiting', 'confirmed') for p in pickings):
                rec.delivery_status = 'processing'
            if not orderlines and service_orderlines and rec.state == 'sale':
                rec.delivery_status = 'delivered'

    @api.depends('expected_date', 'commitment_date')           
    @api.onchange('commitment_date')   
    def _get_days(self):
        for sheet in self:
            if sheet.expected_date and sheet.commitment_date:
                    start_dt = datetime.combine(sheet.expected_date, datetime.min.time())
                    finish_dt = sheet.commitment_date
                    s = finish_dt - start_dt
                    sheet.dias_plazos = (s.days)
            else:
                    sheet.dias_plazos = 0
