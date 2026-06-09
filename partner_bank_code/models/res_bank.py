
from odoo import fields, models


class ResBank(models.Model):
    _inherit = "res.partner.bank"

    type_list = [
        ('C','Corriente'),
        ('M','Maestra'),
        ('A','Ahorros'),
        ('B','Interbancaria'),
        ('CTS', 'CTS'),
    ]

    moneda_bancaria = fields.Many2one("res.currency", string="Moneda", default=162)
    tipo_cuenta = fields.Selection(string="Tipo Cta", selection=type_list, default='A')