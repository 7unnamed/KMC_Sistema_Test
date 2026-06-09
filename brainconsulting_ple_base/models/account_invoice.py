# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError , ValidationError

class AccountOve(models.Model):
	_inherit = 'account.move'

	declared_ple = fields.Boolean(string="Registro declarado", copy=False)
	### CAMPO PARA EVITAR QUE LAS FACTURAS O BOLETAS DECLARADAS EN EL PLE SEAN ELIMINADAS

	## HABILITAR ESOS METODOS O REESTRUCTURARLOS, SON MUY NECESARIOS
	# @api.multi
	# def unlink (self):
	# 	for line in self:
	# 		if line.declared_ple==True:
	# 			raise UserError(_('ESTA(S) FACTURA(S) NO SE PUEDE(N) ELIMINAR , YA SE ENCUENTRA(N) DECLARADA(S) EN SU PLE RESPECTIVO !!!'))
	# 		else:
	# 			return super(AccountInvoice, line).unlink()


	# @api.multi
	# def action_invoice_cancel(self):
	# 	for inv in self:
	# 		if inv.declared_ple == True:
	# 			raise UserError(_('ESTA FACTURA NO SE PUEDE CANCELAR , YA SE ENCUENTRA DECLARADA EN SU PLE RESPECTIVO !!!'))
	# 		else:
	# 			return super(AccountInvoice, inv).action_invoice_cancel()


	# @api.multi
	# def write(self, values):
	# 	if 'state' in values:
	# 		if values.get('state', '') ==  'cancel' and self.declared_ple == True:
	# 			raise UserError(_('ESTA FACTURA NO SE PUEDE EDITAR , YA SE ENCUENTRA DECLARADA EN SU PLE RESPECTIVO !!!'))
	# 	return super(AccountInvoice,self).write(values)
