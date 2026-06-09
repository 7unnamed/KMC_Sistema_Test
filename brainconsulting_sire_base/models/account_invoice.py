# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError , ValidationError

class AccountInvoice(models.Model):
	_inherit = 'account.move'

	declared_sire = fields.Boolean(string="Registro declarado en SIRE", copy=False)