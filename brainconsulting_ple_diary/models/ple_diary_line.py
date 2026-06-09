import pytz
import calendar
import base64
from io import BytesIO, StringIO
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError, Warning
from datetime import datetime, timedelta
from odoo.addons import brainconsulting_ple_base as tools

import logging
_logger=logging.getLogger(__name__)
class PleDiaryLine(models.Model):
	_name='ple.diary.line'

	ple_diary_id=fields.Many2one("ple.diary",string="id PLE", ondelete="cascade" )
	
	######CAMPOS MANY2ONE QUE SERÁN USADOS PARA COMPUTAR LOS VALORES DE LOS CAMPOS DEPENDIENTES !!! TAMBIEN SERÁN USADOS PARA CAMBIAR LOS VALORES EN EL PLE Y 
	## SE VEAN REFLEJADOS EN EL PLE 
	
	move_id=fields.Many2one("account.move", string="Asiento contable" , readonly=True )
	move_line_id=fields.Many2one("account.move.line" , string="Apuntes Contables" , readonly=True)

	########################## NODOS INTERMEDIOS !!!!
	### SERVIRAN PARA MODIFICAR LO CONCERNIENTE A SUNAT  !!!

	# periodo=fields.Char(string="Periodo")
	###  SE EVITA USAR CAMPOS DEFAULT PARA PODER LLENAR CON INFORMACION LOS CAMPOS QUE NO PUDEN SER CALCULADOS POR FALTA DE INFORMACION EN LA DATA DE ASIENTOS CONTABLES !!!!
	periodo=fields.Char(string="Periodo PLE") ### ESTO CORRESPONDE AL MES DE LA CREACIÓN DEL PLE !!!
	
	periodo_apunte=fields.Char(string="Periodo del apunte contable", compute='_compute_campo_periodo_apunte' , store=True , readonly=True ) ### ESTO CORRESPONDE AL MES DE LA CREACIÓN DEL PLE !!!
	asiento_contable=fields.Char(string="Nombre del asiento contable", compute='_compute_campo_asiento_contable' , store=True , readonly=True) #############################
	m_correlativo_asiento_contable=fields.Char(string="M-correlativo asiento contable" ,compute='_compute_campo_m_correlativo_asiento_contable' ,store=True , readonly=True )# 
	codigo_cuenta_desagregado_id=fields.Many2one("account.account" , string="Código cuenta contable desagregado" , compute='_compute_campo_codigo_cuenta_desagregado_id' ,  inverse='_inverse_compute_campo_codigo_cuenta_desagregado_id' , store=True)
	journal_id=fields.Many2one('account.journal' , string="Diario" , compute='_compute_campo_journal_id')
	codigo_cuenta_desagregado=fields.Char(string="Código cuenta contable desagregado" , compute='_compute_campo_codigo_cuenta_desagregado' , store=True )
	codigo_unidad_operacion=fields.Char(string="Código unidad operación" , default="" )
	codigo_centro_costos=fields.Char(string="Código centro de costos" , default="" )
	tipo_moneda_origen= fields.Char(string="Tipo de Moneda de origen" , compute='_compute_campo_tipo_moneda_origen' , store=True, readonly=True   )
	tipo_doc_iden_emisor = fields.Char(string="Tipo Documento Identidad Emisor",compute='_compute_campo_tipo_doc_iden_emisor', store=True , readonly=True  )
	num_doc_iden_emisor= fields.Char(string="Número Documento Identidad Emisor",compute='_compute_campo_num_doc_iden_emisor', store=True , readonly=True )
	tipo_comprobante_pago= fields.Char(string="Tipo de Comprobante Pago" , compute='_compute_campo_tipo_comprobante_pago', store = True , readonly = True  )

	num_serie_comprobante_pago= fields.Char(string="Número serie Comprobante Pago", compute='_compute_campo_num_serie_comprobante_pago', store = True)#, inverse= '_inverse_compute_campo_num_serie_comprobante_pago', store = True , readonly=False )
	num_comprobante_pago= fields.Char(string="Número Comprobante de Pago",compute='_compute_campo_num_comprobante_pago',store = True)# inverse= '_inverse_compute_campo_num_comprobante_pago' ,store = True ,  readonly=False)

	fecha_contable= fields.Date(string="Fecha Contable" , compute='_compute_campo_fecha_contable', store=True  )
	fecha_vencimiento = fields.Date(string="Fecha de vencimiento" , compute='_compute_campo_fecha_vencimiento' , store=True )
	fecha_operacion = fields.Date(string="Fecha de la operación o emisión" , compute='_compute_campo_fecha_operacion' , store=True )
	glosa = fields.Char(string="Glosa o descripción naturaleza de operación" , compute='_compute_campo_glosa' ,inverse = '_inverse_compute_campo_glosa' , readonly=False)
	glosa_referencial = fields.Char(string="Glosa referencial" , default="")
	movimientos_debe = fields.Float(string="Movimientos del Debe" , compute='_compute_campo_movimientos_debe' , store=True)
	movimientos_haber = fields.Float(string="Movimientos del Haber" , compute='_compute_campo_movimientos_haber', store=True)
	dato_estructurado= fields.Char(string="Dato estructurado")# , compute='_compute_campo_dato_estructurado')
	indicador_estado_operacion= fields.Char(string="Dato estado operación" , compute='_compute_campo_indicador_estado_operacion'  )
	# conjunto=fields.Char(string="Libro al que pertenece")  ## este campo servirá para separar los asientos contables en libros

	@api.depends('move_id')
	def _compute_campo_periodo_apunte(self):
		for record in self:
			if record.move_id and record.move_id.date:
				mes = record.move_id.date.month
				record.periodo_apunte = "%s%s00" % (
					record.move_id.date.year,
					('0' + str(mes) if mes < 10 else str(mes))
				)
			else:
				record.periodo_apunte = "YYYYMM00"


	@api.depends('move_id')
	def _compute_campo_asiento_contable(self):
		for record in self:
			record.asiento_contable =record.move_id.name

	@api.depends('move_line_id', 'move_id')
	def _compute_campo_m_correlativo_asiento_contable(self):
		for record in self:
			if record.move_id and record.move_id.line_ids:
				# Filtrar líneas con un código válido
				sorted_lines = sorted(
					[(line.account_id.code or '', line.id) for line in record.move_id.line_ids],
					key=lambda x: x[0]  # Ordenar por código
				)
				# Buscar el índice de la línea actual
				current_line = (record.move_line_id.account_id.code or '', record.move_line_id.id)
				if current_line in sorted_lines:
					record.m_correlativo_asiento_contable = f"M{sorted_lines.index(current_line) + 1}"
				else:
					record.m_correlativo_asiento_contable = ''
			else:
				record.m_correlativo_asiento_contable = ''

	@api.depends('move_line_id')
	def _compute_campo_codigo_cuenta_desagregado_id(self):
		for record in self:
			if record.move_line_id:
				record.codigo_cuenta_desagregado_id = record.move_line_id.account_id
			else:
				record.codigo_cuenta_desagregado_id = False

	@api.depends('move_line_id')
	def _inverse_compute_campo_codigo_cuenta_desagregado_id(self):
		for record in self:
			if record.codigo_cuenta_desagregado_id:
				record.move_line_id.write({'account_id': record.codigo_cuenta_desagregado_id.id})

	@api.depends('codigo_cuenta_desagregado_id')
	def _compute_campo_codigo_cuenta_desagregado(self):
		for record in self:
			record.codigo_cuenta_desagregado = record.codigo_cuenta_desagregado_id.code or ''

	@api.depends('move_id')
	def _compute_campo_tipo_moneda_origen(self):
		for record in self:
			record.tipo_moneda_origen = record.move_id.currency_id.name or ''


	@api.depends('move_line_id')
	def _compute_campo_tipo_doc_iden_emisor(self):
		for record in self:
			record.tipo_doc_iden_emisor = record.move_line_id.partner_id.l10n_latam_identification_type_id.l10n_pe_vat_code or ''

	@api.depends('move_id')
	def _compute_campo_num_doc_iden_emisor(self):
		for record in self:
			record.num_doc_iden_emisor = record.move_id.partner_id.vat if record.move_id.partner_id.vat else record.move_line_id.partner_id.vat or ''

	@api.depends('move_line_id')
	def _compute_campo_tipo_comprobante_pago(self):
		for record in self:
			move = record.move_line_id.move_id
			if move and move.move_type in ['out_invoice', 'in_invoice', 'out_refund', 'in_refund']:
				journal = move.journal_id
				record.tipo_comprobante_pago = (
					journal.l10n_latam_document_type_id.code if journal and journal.l10n_latam_document_type_id else '00'
				)
			else:
				record.tipo_comprobante_pago = '00'

	@api.depends('move_line_id')
	def _compute_campo_num_serie_comprobante_pago(self):
		for record in self:
			move = record.move_line_id.move_id
			if move:
				# Priorizar ref, luego payment_reference, luego name
				reference = (
					move.ref if move.ref and '-' in move.ref
					else move.payment_reference if move.payment_reference and '-' in move.payment_reference
					else move.name if move.name and '-' in move.name
					else ''
				)
				if reference and '-' in reference:  # Validar que tiene guion
					parts = reference.split('-')
					if len(parts) == 2 and parts[0].isalnum() and parts[1].isdigit():  # Validar formato esperado!!!
						record.num_serie_comprobante_pago = parts[0]
					else:
						record.num_serie_comprobante_pago = ''  # Formato inválido
				else:
					record.num_serie_comprobante_pago = ''
			else:
				record.num_serie_comprobante_pago = ''

	@api.depends('move_line_id')
	def _compute_campo_num_comprobante_pago(self):
		for record in self:
			move = record.move_line_id.move_id
			if move:
				# Priorizar ref, luego payment_reference, luego name
				reference = (
					move.ref if move.ref and '-' in move.ref
					else move.payment_reference if move.payment_reference and '-' in move.payment_reference
					else move.name if move.name and '-' in move.name
					else ''
				)
				if reference and '-' in reference:  # Validar que tiene guion
					parts = reference.split('-')
					if len(parts) == 2 and parts[0].isalnum() and parts[1].isdigit():  # Validar formato esperado!!!
						record.num_comprobante_pago = parts[1]
					else:
						record.num_comprobante_pago = '0'  # Formato inválido
				else:
					record.num_comprobante_pago = '0'
			else:
				record.num_comprobante_pago = '0'

	@api.depends('move_line_id')
	def _compute_campo_fecha_contable(self):
		for record in self:
			if record.move_line_id:
				record.fecha_contable = record.move_line_id.date
			else:
				record.fecha_contable = False

	@api.depends('move_line_id')
	def _compute_campo_fecha_vencimiento(self):
		for record in self:

			record.fecha_vencimiento = record.move_line_id.date_maturity

	@api.depends('move_line_id')
	def _compute_campo_fecha_operacion(self): ## FECHA OPERACION O FECHA EMISION DE LA FACTURA !!!
		for record in self:
			record.fecha_operacion = record.move_line_id.date

	@api.depends('move_line_id')
	def _compute_campo_glosa(self): #####EN ESTE CAMPO SE COLOCA LA DESCRIPCIÓN DE UN APUNTE CONTABLE , QUE EN ESTE CASO SERÁ LA ETIQUETA DEL APUNTE CONTABLE !!!
		for record in self:

			record.glosa= record.move_line_id.name or '-'

	@api.depends('move_line_id')
	def _inverse_compute_campo_glosa(self):
		for record in self:
			record.move_line_id.write({'name',record.glosa})


	@api.depends('move_line_id')
	def _compute_campo_movimientos_debe(self):
		for record in self:

			record.movimientos_debe = format(record.move_line_id.debit , ".2f")


	@api.depends('move_line_id')
	def _compute_campo_movimientos_haber(self):
		for record in self:

			record.movimientos_haber = format(record.move_line_id.credit, ".2f")


	#@api.one
	#@api.depends('move_line_id')
	#def _compute_campo_dato_estructurado(self):
	#	# SE PODRIA USAR UN SEARCH EN EL MODELO PLE.PURCHASE.LINE PERO EN CASO ESTE PLE NO EXISTA AUN PUES ARROJARA UN ERROR
	#	#ENTONCES DADO QUE EL DATO ESTRUCTURADO SE CALCULA = COD_LIBRO & CAMPO1 & CAMPO2 & CAMPO3 DEL PLE DE COMPRAS Y VENTAS
	#	dato=''
	#	valor_campo_3=''
	#	line= self.move_line_id.invoice_id
	#	if line:
	#		if line.type in ['out_invoice' , 'out_refund' ] :
	#			dato += '140100'
	#			if tools.getDateYYYYMM(line.date) == tools.getDateYYYYMM(line.date_invoice):
	#				if line.state=='cancel':
	#					valor_campo_3='M2'
	#				else:
	#					valor_campo_3='M1'
	#			elif tools.getDateYYYYMM(line.date) > tools.getDateYYYYMM(line.date_invoice):
	#				valor_campo_3='M8'
			
	#		elif str(line.partner_id.type_document.code)=='0':
	#			dato += '080200'
	#			if(tools.getDateYYYYMM(line.date) > tools.getDateYYYYMM(line.date_invoice)):
	#				valor_campo_3 ='M9'
	#			else:
	#				valor_campo_3 ='M0'

	#		else:
	#			dato += '080100'
				
	#			if(tools.getDateYYYYMM(line.date) > tools.getDateYYYYMM(line.date_invoice)):
	#				if(line.amount_tax==0):
	#					valor_campo_3='M7'
	#				elif(line.amount_tax>0):
	#					valor_campo_3='M6'
	#			elif(tools.getDateYYYYMMDD(line.date ) >= tools.getDateYYYYMMDD(line.date_invoice)):
	#				if(line.amount_tax==0):
	#					valor_campo_3='M0'
	#				elif(line.amount_tax>0):
	#					valor_campo_3='M1'
	#
	#		dato += "&" + str(tools.getDateYYYYMM(line.date)) + "00&" +  str(line.move_name) + "&" + valor_campo_3
	#	self.dato_estructurado=dato

	@api.depends('fecha_operacion', 'fecha_contable', 'periodo')
	def _compute_campo_indicador_estado_operacion(self):
		for record in self:
		# 	if record.fecha_operacion:
		# 		if record.fecha_contable and record.periodo:
		# 			if record.fecha_contable.strftime('%Y%m') >= record.periodo:
		# 				record.indicador_estado_operacion = '1'
		# 			else:
		# 				record.indicador_estado_operacion = '1'
		# 		else:
		# 			record.indicador_estado_operacion = '1'
		# 	else:
		# 		record.indicador_estado_operacion = '1'

			if record.fecha_operacion:

				if tools.getDateYYYYMMDD(record.fecha_contable) >= (record.periodo or ''):
					record.indicador_estado_operacion = '1'
				else:
					record.indicador_estado_operacion = '8'
			# elif tools.getDateYYYYMMDD(self.fecha_contable) >=  tools.getDateYYYYMMDD(self.fecha_operacion) :
			# 	self.indicador_estado_operacion='8'
			# else:
			# 	self.indicador_estado_operacion='9'
			else:
				record.indicador_estado_operacion = '1'

	###################################################################################
	def _convert_object_date(self, date):
		# parametro date que retorna un valor vacio o el foramto 01/01/2100 dia/mes/año
		if date:
			return date.strftime('%d/%m/%Y')
		else:
			return ''
	##################################################################################