from odoo import models, fields

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    constancia_retencion = fields.Char(string="Constancia Retención")