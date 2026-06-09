# -*- coding: utf-8 -*-

from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    monto_detraccion = fields.Float(string="Detracción (S/.)", store=True)
    monto_detraccion_usd = fields.Float(string="Detracción ($)", store=True)
    tipo_detraccion = fields.Many2one('l10n_pe_edi.catalog.54', string='Sujetos a Detracción')
    porcentaje_detraccion = fields.Float(string='Detracción (%):',store=True, related="tipo_detraccion.rate")
    detraccion_pagada = fields.Boolean(string="Detracción Pagada")

    @api.onchange('tipo_detraccion')
    def _calcula_detraccion(self):
        for rec in self:
            type_list = ['out_invoice', 'out_refund', 'in_invoice', 'in_refund']
            if rec.porcentaje_detraccion > 0 and rec.move_type in type_list:
                _total = abs(rec.amount_total_signed)
                rec.monto_detraccion = round((_total * rec.porcentaje_detraccion) / 100)
                rec.narration = "OPERACIÓN SUJETA AL SISTEMA DE PAGO DE OBLIGACIONES CON EL GOBIERNO CENTRAL (DEC.LEG. 940)" + str(rec.porcentaje_detraccion)+ "% A CTA BANCO NACIÓN 00-000-579297 BS.030"
            if self.currency_id.name == 'USD':
                rec.monto_detraccion_usd = rec.monto_detraccion / rec.rate_pe
            else:
                rec.monto_detraccion_usd = 0




