from odoo import models, fields, api
import io
import xlsxwriter
import base64
from datetime import datetime, timedelta
from odoo.exceptions import UserError
from odoo.tools.misc import format_date


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    category = fields.Selection([
        ('A', '(A) Saldo Inicial'),
        ('B', '(B) Ingresos'),
        ('C', '(C) Egresos'),
        ('D', '(D) mpuestos y Aportes'),
        ('E', '(E) Poveedores'),
        ('F', '(F) Obligaciones Financieras'),
        ('G', '(G) Otros Gastos Corrientes'),
        ('H', '(A+B-C) Saldo final')
    ], string="Categoría KMC", related="account_id.category", store=True)