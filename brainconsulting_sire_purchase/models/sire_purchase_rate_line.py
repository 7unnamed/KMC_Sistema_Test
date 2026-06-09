# -*- coding: utf-8 -*-
import pytz
import calendar
import base64
from io import BytesIO, StringIO
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError, Warning
from datetime import datetime, timedelta
from odoo.addons import brainconsulting_sire_base as tools

import logging
_logger=logging.getLogger(__name__)


class SirePurchaseRateLine(models.Model):
	_name='sire.purchase.rate.line'
	_description = "SIRE PURCHASE RATE LINE"

	sire_purchase_id=fields.Many2one("sire.purchase",string="ID SIRE",ondelete='cascade',readonly=True)

	currency_id=fields.Many2one("res.currency",string="Código moneda",readonly=True)

	fecha_emision_comprobante=fields.Date(string="Fecha emisión Comprobante",readonly=True)
	
	tipo_cambio=fields.Float(string="Tipo de Cambio",
		compute='_compute_campo_tipo_cambio',store=True,digits=(12,3))

	inverted_tipo_cambio=fields.Float(string="Tipo de Cambio Invertido",
		compute='_compute_campo_inverted_tipo_cambio',store=True,digits=(12,8)) 


	@api.depends('currency_id','fecha_emision_comprobante')
	def _compute_campo_tipo_cambio(self):
		for rec in self:
			if rec.currency_id and rec.fecha_emision_comprobante:
				query="select rate from res_currency_rate where currency_id=%s and name<='%s' and company_id=%s order by name desc limit 1"%(
					rec.currency_id.id,
					rec.fecha_emision_comprobante,
					rec.sire_purchase_id.company_id.id)

				if query:
					self.env.cr.execute(query)
					records = self.env.cr.dictfetchall()

					if records:
						rec.tipo_cambio=format(records[0]['rate'] or 0.00,".3f")


	@api.depends('tipo_cambio')
	def _compute_campo_inverted_tipo_cambio(self):
		for rec in self:
			if rec.tipo_cambio:
				rec.inverted_tipo_cambio = 1/rec.tipo_cambio or 0.000