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

color_red='#F90620'
color_green='#0FEC37'

class SireSaleLine(models.Model):
	_name='sire.sale.line'
	_description = "SIRE Sale Line"

	sire_sale_id=fields.Many2one("sire.sale",string="ID SIRE" , ondelete='cascade' , readonly=True )

	invoice_id=fields.Many2one("account.move" , string="Documento" , ondelete="cascade",readonly= True)

	invoice_id_2=fields.Many2one("account.move", string="Documento de origen" , compute='compute_invoice_id_2',store=True,readonly=True)

	fecha_emision_comprobante=fields.Date(string="Fecha emisión Comprobante",readonly=True) # !!
	fecha_vencimiento=fields.Date(string="Fecha de vencimiento",readonly=True) # !!
	tipo_comprobante=fields.Char(string="Tipo de Comprobante",readonly = True) # !!
	serie_comprobante=fields.Char(string="Serie del Comprobante",readonly=True) # !!
	numero_comprobante=fields.Char(string="Número Comprobante",readonly=True) # !!
	tipo_documento_cliente=fields.Char(string="Tipo Documento Cliente",readonly=True) # !!
	numero_documento_cliente=fields.Char(string="Número Documento Identidad Cliente",readonly=True) # !!
	razon_social=fields.Char(string="Razón Social Cliente",readonly=True) # !!

	ventas_valor_facturado_exportacion = fields.Float(string="Valor Facturado Exportación" ,compute='_compute_campo_ventas_valor_facturado_exportacion' ,store=True,readonly=True)  # !!
	ventas_base_imponible_operacion_gravada = fields.Float(string="Base Imponible Operación Gravada" ,compute='_compute_campo_ventas_base_imponible_operacion_gravada' ,store=True,readonly=True) # !!
	ventas_descuento_base_imponible = fields.Float(string="Descuento Base Imponible" ,default=0.00 ,readonly=True)  # !!
	ventas_igv = fields.Float(string="IGV y/o Impuesto Promoción Municipal" ,compute='_compute_campo_impuestos' ,store=True,readonly=True) 
	ventas_descuento_igv = fields.Float(string="Descuento del IGV" , default=0.00 ,readonly=True) 
	ventas_importe_operacion_exonerada = fields.Float(string="Importe total operación exonerada" ,compute='_compute_campo_ventas_importe_operacion_exonerada' ,store=True,readonly=True)  # !!
	ventas_importe_operacion_inafecta = fields.Float(string="Importe total operación inafecta" ,compute='_compute_campo_ventas_importe_operacion_inafecta' ,store=True,readonly=True)  # !!
	isc=fields.Float(string="ISC",default=0.00 , readonly=False) # !!
	ventas_base_imponible_arroz_pilado=fields.Float(string="Base Imponible Arroz Pilado",default=0.00,readonly=True) # !!
	ventas_impuesto_arroz_pilado = fields.Float(string="Impuesto Arroz Pilado",default=0.00 ,readonly=True) # !!

	impuesto_consumo_bolsas_plastico=fields.Float(string="Impuesto al Consumo de las Bolsas de Plástico",default=0.00 ,readonly=True, compute='_compute_campo_impuestos', store=True)

	otros_impuestos=fields.Float(string="Otros conceptos tributarios",default=0.00 ,readonly=True, compute='_compute_campo_impuestos', store=True) # !!
	importe_total_comprobante=fields.Float(string="Importe Total comprobante", compute='_compute_campo_importe_total_comprobante' , store=True , readonly=True) # !!
	codigo_moneda=fields.Char(string="Código Moneda" , compute='_compute_campo_codigo_moneda' , store=True , readonly=True) # !!
	tipo_cambio=fields.Float(string="Tipo de Cambio", compute='_compute_campo_tipo_cambio', store=True , readonly=True, digits = (12,3)) # !!

	fecha_emision_original=fields.Date(string="Fecha Emision Comprobante Original", compute='_compute_campo_fecha_emision_original' ,store=True , readonly=True)
	tipo_comprobante_original=fields.Char(string="Tipo Comprobante Original", compute='_compute_campo_tipo_comprobante_original' , store=True  , readonly=True)
	serie_comprobante_original=fields.Char(string="Serie Comprobante Original", compute='_compute_campo_serie_comprobante_original' ,store=True , readonly=True)
	numero_comprobante_original=fields.Char(string="Nùmero Comprobante Original", compute='_compute_campo_numero_comprobante_original', store=True , readonly=True)
	
	ventas_identificacion_contrato_operadores = fields.Char(string="Identificación Contrato Operadores Irregulares" ,readonly=True)
	error_1 = fields.Char(string="Error Tipo 1" , readonly=True)
	ventas_indicador_comprobantes_medios_pago = fields.Char(string="Indicador Comprobantes cancelados con medios de pago" ,readonly=True)
	estado_FE=fields.Char(string="Estado FE",readonly=True)
	################################################################
	#alert = fields.Char(string='Alerta',readonly=True)

	@api.depends('invoice_id')
	def _compute_campo_ventas_valor_facturado_exportacion(self):
		for line in self:
			inv = line.invoice_id
			if inv and inv.l10n_pe_edi_operation_type == '0200':
				line.ventas_valor_facturado_exportacion = format(
					inv.total_amount_exonerado * line.tipo_cambio *
					(((inv.move_type == "out_refund") * -2) + 1) * ((inv.state != 'cancel') * 1),
					".2f"
				)
			else:
				line.ventas_valor_facturado_exportacion = "0.00"

	@api.depends('invoice_id', 'tipo_cambio')
	def _compute_campo_ventas_base_imponible_operacion_gravada(self):
		for line in self:
			if line.invoice_id and line.tipo_cambio:
				try:
					tipo_cambio = float(line.tipo_cambio)
				except (ValueError, TypeError):
					tipo_cambio = 1.0  # Valor por defecto en caso de error
				valor = (
						line.invoice_id.amount_total
						* tipo_cambio
						* (((line.invoice_id.move_type == "out_refund") * -2) + 1)
						* ((line.invoice_id.state != 'cancel') * 1)
				)
				line.ventas_base_imponible_operacion_gravada = format(valor, ".2f")
			else:
				line.ventas_base_imponible_operacion_gravada = "0.00"

	@api.depends('invoice_id')
	def _compute_campo_ventas_importe_operacion_exonerada(self):
		self.ventas_importe_operacion_exonerada = 0.00



	@api.depends('invoice_id')
	def _compute_campo_ventas_importe_operacion_inafecta(self):
		self.ventas_importe_operacion_inafecta = 0.00


	###################################################################################################################

	@api.depends('invoice_id', 'tipo_cambio')
	def _compute_campo_impuestos(self):
		for line in self:
			if line.invoice_id and line.tipo_cambio:
				try:
					tipo_cambio = float(line.tipo_cambio)
				except (ValueError, TypeError):
					tipo_cambio = 1.0  # Valor de seguridad

				sign = -1 if line.invoice_id.move_type == "out_refund" else 1
				factor_estado = 1 if line.invoice_id.state != 'cancel' else 0

				base = line.invoice_id.amount_tax or 0.0


				valor_igv = base * tipo_cambio * sign * factor_estado

				line.ventas_igv = format(valor_igv, ".2f")
				line.otros_impuestos = 0.00
				line.impuesto_consumo_bolsas_plastico = 0.00
			else:
				line.ventas_igv = "0.00"
				line.otros_impuestos = 0.00
				line.impuesto_consumo_bolsas_plastico = 0.00

	@api.depends('invoice_id', 'sire_sale_id')
	def _compute_campo_tipo_cambio(self):
		for line in self:

			invoice = line.invoice_id
			sire_sale = line.sire_sale_id

			if not invoice or not sire_sale:
				line.tipo_cambio = format(1.00, ".3f")
				continue

			if invoice.move_type == "out_refund":

				reversed_invoice = invoice.reversed_entry_id

				if reversed_invoice:
					if reversed_invoice.currency_id and sire_sale.company_id.currency_id != reversed_invoice.currency_id:
						if reversed_invoice.rate_pe:
							line.tipo_cambio = format(reversed_invoice.rate_pe, ".3f")
						else:
							query = """
	                            SELECT rate FROM res_currency_rate
	                            WHERE currency_id = %s AND name <= %s AND company_id = %s
	                            ORDER BY name DESC LIMIT 1
	                        """ % (
								reversed_invoice.currency_id.id,
								repr(reversed_invoice.invoice_date),  # asegúrate de que sea string SQL-safe
								sire_sale.company_id.id
							)
							self.env.cr.execute(query)
							records = self.env.cr.dictfetchall()
							line.tipo_cambio = format(records[0]['rate'] if records else 0.00, ".3f")
					else:
						line.tipo_cambio = format(1.00, ".3f")

				else:
					if invoice.currency_id and sire_sale.company_id.currency_id != invoice.currency_id:
						if invoice.rate_pe:
							line.tipo_cambio = format(invoice.rate_pe, ".3f")
						else:
							query = """
	                            SELECT rate FROM res_currency_rate
	                            WHERE currency_id = %s AND name <= %s AND company_id = %s
	                            ORDER BY name DESC LIMIT 1
	                        """ % (
								invoice.currency_id.id,
								repr(invoice.invoice_date),
								sire_sale.company_id.id
							)
							self.env.cr.execute(query)
							records = self.env.cr.dictfetchall()
							line.tipo_cambio = format(records[0]['rate'] if records else 0.00, ".3f")
					else:
						line.tipo_cambio = format(1.00, ".3f")

			else:
				if invoice.currency_id and sire_sale.company_id.currency_id != invoice.currency_id:
					if invoice.rate_pe:
						line.tipo_cambio = format(invoice.rate_pe, ".3f")
					else:
						query = """
	                        SELECT rate FROM res_currency_rate
	                        WHERE currency_id = %s AND name <= %s AND company_id = %s
	                        ORDER BY name DESC LIMIT 1
	                    """ % (
							invoice.currency_id.id,
							repr(invoice.invoice_date),
							sire_sale.company_id.id
						)
						self.env.cr.execute(query)
						records = self.env.cr.dictfetchall()
						line.tipo_cambio = format(records[0]['rate'] if records else 0.00, ".3f")
				else:
					line.tipo_cambio = format(1.00, ".3f")


	####################################################################################################################

	@api.depends('invoice_id', 'tipo_cambio')
	def _compute_campo_importe_total_comprobante(self):
		for line in self:
			invoice = line.invoice_id
			signo = (invoice.move_type == "out_refund") * (-2) + 1
			tipo_cambio = line.tipo_cambio or 1

			# Aquí pon tu lógica final del cálculo (esto es solo un ejemplo genérico):
			line.importe_total_comprobante = format(invoice.amount_total * tipo_cambio * signo, ".2f")

	@api.depends('invoice_id')
	def _compute_campo_codigo_moneda(self):
		for line in self:
			if line.invoice_id and line.invoice_id.currency_id:
				line.codigo_moneda = line.invoice_id.currency_id.name or ''
			else:
				line.codigo_moneda = ''

	@api.depends('invoice_id')
	def compute_invoice_id_2(self):
		for line in self:
			reversed = line.invoice_id.reversed_entry_id
			line.invoice_id_2 = reversed[0] if reversed else None

	#####################################################################################

	@api.depends('invoice_id_2')
	def _compute_campo_fecha_emision_original(self):
		for line in self:
			doc_type = line.invoice_id.l10n_latam_document_type_id
			if doc_type and doc_type.code in ['07', '08']:
				if line.invoice_id_2:
					line.fecha_emision_original = line.invoice_id_2.invoice_date or None
				else:
					line.fecha_emision_original = line.invoice_id.invoice_date or None
			else:
				line.fecha_emision_original = None

	@api.depends('invoice_id_2')
	def _compute_campo_tipo_comprobante_original(self):
		for line in self:
			doc_type = line.invoice_id.l10n_latam_document_type_id
			if doc_type and doc_type.code in ['07', '08']:
				if line.invoice_id_2:
					line.tipo_comprobante_original = line.invoice_id_2.l10n_latam_document_type_id.code or ''
				else:
					line.tipo_comprobante_original = (
						line.invoice_id.l10n_latam_document_type_id.code
						if line.invoice_id.l10n_latam_document_type_id else ''
					)
			else:
				line.tipo_comprobante_original = ''

	@api.depends('invoice_id_2')
	def _compute_campo_serie_comprobante_original(self):
		for line in self:
			doc_type = line.invoice_id.l10n_latam_document_type_id
			if doc_type and doc_type.code in ['07', '08']:
				if line.invoice_id_2:
					line.serie_comprobante_original = line.invoice_id_2.l10n_pe_edi_reversal_serie or ''
				else:
					partes_correlativo = (line.invoice_id.l10n_pe_edi_reversal_number or '').split('-')
					if len(partes_correlativo) > 1:
						line.serie_comprobante_original = partes_correlativo[0]
					else:
						line.serie_comprobante_original = ''
			else:
				line.serie_comprobante_original = ''

	@api.depends('invoice_id_2')
	def _compute_campo_numero_comprobante_original(self):
		for line in self:
			doc_type = line.invoice_id.l10n_latam_document_type_id
			if doc_type and doc_type.code in ['07', '08']:
				if line.invoice_id_2:
					line.numero_comprobante_original = line.invoice_id_2.reversed_entry_id.name or ''
				else:
					partes_correlativo = (line.invoice_id.name or '').split('-')
					if len(partes_correlativo) > 1:
						line.numero_comprobante_original = partes_correlativo[1]
					else:
						line.numero_comprobante_original = ''
			else:
				line.numero_comprobante_original = ''
