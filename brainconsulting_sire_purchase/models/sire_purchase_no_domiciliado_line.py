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

class SirePurchaseNoDomiciliadoLine(models.Model):
	_name='sire.purchase.no.domiciliado.line'
	_description = "SIRE PURCHASE NO DOMICILIADO LINE"

	sire_purchase_id=fields.Many2one("sire.purchase",string="ID SIRE" , ondelete='cascade' , readonly=True )

	invoice_id=fields.Many2one("account.move" , string="Documento" , ondelete="cascade",readonly= True)

	#####################################################################################################################################

	partner_id=fields.Many2one("res.partner", string="Proveedor" , compute='compute_partner_id',store=True) 
	currency_id=fields.Many2one("res.currency",string="Código moneda" , compute='compute_currency_id',store=True) 
	fecha_emision_comprobante=fields.Date(string="Fecha emisión Comprobante",store=True) ##
	tipo_comprobante=fields.Char(string="Tipo de Comprobante",readonly=True) ## 
	serie_comprobante=fields.Char(string="Serie del Comprobante") ##
	numero_comprobante=fields.Char(string="Número Comprobante",store=True) ##
	valor_adquisiciones=fields.Float(string="Valor Adquisiciones" ,default=0.00 , store=True)
	otros_conceptos_adicionales=fields.Float(string="Conceptos Adicionales" ,default=0.00, store=True) 
	importe_total=fields.Float(string="Importe Adquisiciones Registradas", compute='compute_campo_importe_total' , store=True , readonly=True)
	tipo_comprobante_credito_fiscal=fields.Char(string="Tipo Comprobante Crédito fiscal", store=True)
	serie_comprobante_credito_fiscal=fields.Char(string="Serie Comprobante Crédito fiscal", store=True)
	anio_emision_DUA=fields.Char(string="Año Emisión DUA",store=True,default='0') ## 
	numero_comprobante_pago_impuesto=fields.Char(string="Número Comprobante Pago Impuesto", store=True)
	retencion_igv = fields.Float(string="Retención IGV", store=True , default=0.00 )
	codigo_moneda=fields.Char(string="Código Moneda",compute='compute_campo_codigo_moneda',store=True,readonly=True) ##
	tipo_cambio=fields.Float(string="Tipo de Cambio",compute='compute_campo_tipo_cambio',store=True,digits=(12,3)) ##
	pais_residencia = fields.Char(string="Pais residencia", compute='compute_campo_pais_residencia',store=True)
	razon_social = fields.Char(string="Razón Social no domiciliado",store=True) ##
	domicilio_extranjero = fields.Char(string="Domicilio en Extranjero", compute='compute_campo_domicilio_extranjero',store=True)
	numero_identificacion = fields.Char(string="Número Identificación",store=True) ##
	identificacion_beneficiario=fields.Char(string="Número Identificación beneficiario", store=True)
	razon_social_beneficiario=fields.Char(string="Razón social beneficiario", store=True)
	pais_beneficiario=fields.Char(string="Pais residencia beneficiario", store=True)
	vinculo_sujeto_beneficiario = fields.Char(string="Vinculo sujeto-beneficiario", store=True)
	renta_bruta = fields.Float(string="Renta Bruta", store=True ,default=0.00) 
	deduccion_costo_capital = fields.Float(string="Deducción/Costo capital", store=True , default = 0.00 ) 
	renta_neta = fields.Float(string="Renta Neta", store=True , default=0.00 ) 
	tasa_retencion = fields.Float(string="Tasa de retención", store=True , default=0.00 ) 
	impuesto_retenido = fields.Float(string="Impuesto retenido", store=True , default=0.00 )
	convenios_evitar_doble_imposicion =  fields.Char(string="Convenios para evitar doble imposición" , default='00', store=True ) 
	exoneracion_aplicada = fields.Char(string="Exoneración aplicada", store=True) 
	tipo_renta = fields.Char(string="Tipo Renta" , default='00', store=True) 
	modalidad_servicio_sujeto= fields.Char(string="Modalidad del servicio", store=True ) 
	aplicacion_ley_impuesto_renta = fields.Char(string="Aplicación Art.76° L.I.R" , store=True ) 
	car = fields.Char(string="CAR",compute="compute_campo_car",store=True) ##
	
	################################################################

	@api.depends('invoice_id', 'numero_identificacion', 'tipo_comprobante', 'serie_comprobante', 'numero_comprobante')
	def compute_campo_car(self):
		for rec in self:
			if rec.invoice_id:
				rec.car = "%s%s%s%s" % (
					rec.numero_identificacion or '',
					rec.tipo_comprobante or '',
					rec.serie_comprobante or '',
					(rec.numero_comprobante or '').zfill(10)
				)


	@api.depends('invoice_id')
	def compute_partner_id(self):
		for rec in self:
			if rec.invoice_id:
				rec.partner_id= rec.invoice_id.partner_id


	@api.depends('invoice_id')
	def compute_currency_id(self):
		for rec in self:
			if rec.invoice_id:
				rec.currency_id= rec.invoice_id.currency_id



	######################################################
	@api.depends('invoice_id','valor_adquisiciones','otros_conceptos_adicionales','tipo_cambio')
	def compute_campo_importe_total(self):
		for rec in self:
			if rec.invoice_id:
				rec.importe_total=format((rec.valor_adquisiciones + rec.otros_conceptos_adicionales)*rec.tipo_cambio*( (rec.invoice_id.move_type=="in_refund")*(-2)+1 ),".2f")
		

	###################################################################################################################
	
	@api.depends('invoice_id')
	def compute_campo_tipo_cambio(self):
		for rec in self:
			if rec.invoice_id.move_type=="in_refund":

				if rec.invoice_id.reversed_entry_id:
					rec.tipo_cambio=format(rec.invoice_id.reversed_entry_id.rate_pe or 0.00,".3f")
				else:
					rec.tipo_cambio=format(rec.invoice_id.rate_pe or 0.00,".3f")
			else:
				rec.tipo_cambio=format(rec.invoice_id.rate_pe,".3f")



	@api.depends('partner_id')
	def compute_campo_pais_residencia(self):
		for rec in self:
			rec.pais_residencia=rec.partner_id.country_id and rec.partner_id.country_id.codigo_sunat or ''



	@api.depends('partner_id')
	def compute_campo_domicilio_extranjero(self):
		for rec in self:
			rec.domicilio_extranjero = rec.partner_id.street



	@api.depends('invoice_id')
	def compute_campo_codigo_moneda(self):
		for rec in self:
			if rec.invoice_id:
				rec.codigo_moneda=rec.invoice_id.currency_id.name or ''

	#####################################################################################################