# -*- coding: utf-8 -*-

import json
import logging
import math
import re
import time
import datetime
import requests
import dateutil.parser

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, tools
from odoo.exceptions import Warning, UserError
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT


class Currency(models.Model):
    _inherit = "res.currency"
    _description = "Currency"

    @api.depends('rate_ids.rate')
    def _compute_current_rate_pe(self):
        date = self._context.get('date') or fields.Date.today()
        company = self.env['res.company'].browse(self._context.get('company_id')) or self.env.company
        currency_rates = self._get_rates_pe(company, date)
        for currency in self:
            if currency.id in currency_rates:
                cambio_compra = currency_rates.get(currency.id).get('cambio_compra', 1.0)
                rate_pe = currency_rates.get(currency.id).get('rate_pe', 1.0)
            else:
                rate_pe = 1.0
                cambio_compra = 1.0
            currency.rate_pe = rate_pe
            currency.cambio_compra = cambio_compra

    rate_pe = fields.Float(
        compute='_compute_current_rate_pe',
        string='Peruvian format',
        digits=(12, 3),
        help='Currency rate in peruvian format.',
    )
    cambio_compra = fields.Float(
        compute='_compute_current_rate_pe',
        string='TC Compra',
        digits=(12, 3),
    )
    
    def _get_rates_pe(self, company, date):
        self.env['res.currency.rate'].flush(['cambio_compra', 'rate_pe', 'currency_id', 'company_id', 'name'])
        query = """SELECT c.id,
                          COALESCE((SELECT r.cambio_compra FROM res_currency_rate r
                                  WHERE r.currency_id = c.id AND r.name <= %(fecha)s
                                    AND (r.company_id IS NULL OR r.company_id = %(company_id)s)
                               ORDER BY r.company_id, r.name DESC
                                  LIMIT 1), 1.0) AS cambio_compra,
                          COALESCE((SELECT r.rate_pe FROM res_currency_rate r
                                  WHERE r.currency_id = c.id AND r.name <= %(fecha)s
                                    AND (r.company_id IS NULL OR r.company_id = %(company_id)s)
                               ORDER BY r.company_id, r.name DESC
                                  LIMIT 1), 1.0) AS rate_pe
                   FROM res_currency c
                   WHERE c.id IN %(currency_id)s"""
        self._cr.execute(query, {
            'fecha': date,
            'company_id': company.id,
            'currency_id': tuple(self.ids),
        })
        res = self._cr.fetchall()
        currency_rates = {}
        for record in res:
            currency_rates[record[0]] = {
                'cambio_compra': record[1],
                'rate_pe': record[2],
            }
        return currency_rates




class CurrencyRate(models.Model):
    _inherit = "res.currency.rate"
    _description = "Currency Rate"

    rate_pe = fields.Float(
        string='TC Venta',
        digits=(12, 3),
        default=1.0,
        help='Currency rate in peruvian format. Ex: 3.25 when $1 = S/. 3.25',
    )
    cambio_compra = fields.Float(
        string='TC Compra',
        digits=(12, 3),
    )

    @api.onchange('rate_pe')
    def onchange_rate_pe(self):
        if self.rate_pe > 0:
            self.rate = 1 / self.rate_pe
        else:
            raise UserError('El valor debe ser mayor a cero')

    def actualizacion_automatica_sbs(self, date=False):
        if not date:
            date = fields.Date.context_today(self)
            date = (date - relativedelta(days=1)).strftime('%Y-%m-%d')
        code_ws = 'PD04640PD-PD04639PD'
        url = "https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{0}/json/{1}/{1}/ing".format(code_ws, date)
        res = requests.get(url)
        if res.text == '\nNo hay información disponible para la consulta solicitada':
            return True
        data = res.json()
        if 'periods' in data and 'values' in data['periods'][0]:
            cambio_compra = float(data['periods'][0]['values'][0])
            rate_pe = float(data['periods'][0]['values'][1])
            rate_id = self.create({
                'currency_id': self.env.ref('base.USD').id,
                'cambio_compra': cambio_compra,
                'name': date,
                'rate_pe': rate_pe,
            })
            rate_id.onchange_rate_pe()
        return True
