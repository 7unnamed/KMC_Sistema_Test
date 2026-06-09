# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError


class AccountAccount(models.Model):
    _inherit = "account.account"

    category = fields.Selection([
        ('A', '(A) Saldo Inicial'),
        ('B', '(B) Ingresos'),
        ('C', '(C) Egresos'),
        ('D', '(D) mpuestos y Aportes'),
        ('E', '(E) Poveedores'),
        ('F', '(F) Obligaciones Financieras'),
        ('G', '(G) Otros Gastos Corrientes'),
        ('H', '(A+B-C) Saldo final')
    ], string="Categoría KMC", required=True)