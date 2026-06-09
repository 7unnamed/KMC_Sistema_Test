# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import json
import logging
import math
import re
import time
import datetime
import requests

from odoo import api, fields, models, tools, _
from odoo.exceptions import Warning, UserError
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT


class AccountMove(models.Model): 
    _inherit = "account.move"

    @api.depends('invoice_date', 'currency_id')
    def _compute_rate_pe(self):
        for record in self:
            rate_pe = 1
            date = record.date
            if not date:
                date = fields.Date.context_today(self)
            tipo_cambio = self.env['res.currency.rate'].search([
                ('currency_id', '=', record.currency_id.id),
                ('name', '<=', date),
            ], order='name desc', limit=1).rate_pe
            if tipo_cambio:
                rate_pe = tipo_cambio
            record.rate_pe = rate_pe

    rate_pe = fields.Float(
        string='Tipo de Cambio',
        store=True,
        compute='_compute_rate_pe',
        digits=(12, 3),
    )
    fecha_compra = fields.Date(string='Fecha Compra')
    analytic_account_id = fields.Many2one("account.analytic.account", string="Centro de Costo", compute="_compute_analytic_account", inverse="_inverse_analytic_account")
    usuario_responsable = fields.Many2one('res.users', string="Usuario Responsable")

    @api.depends("line_ids.analytic_account_id")
    def _compute_analytic_account(self):
        for rec in self:
            account = rec.mapped("line_ids.analytic_account_id")
            if len(account) == 1:
                rec.analytic_account_id = account
            else:
                rec.analytic_account_id = False

    def _inverse_analytic_account(self):
        for rec in self:
            if rec.analytic_account_id:
                for line in rec.line_ids:
                    line.analytic_account_id = rec.analytic_account_id

    def actualizar_rate_pe(self):
        move_ids = self.search([
            ('move_type', 'in', ['out_invoice', 'out_refund', 'in_invoice', 'in_refund'])
        ])
        for move_id in move_ids:
            move_id._compute_rate_pe()
