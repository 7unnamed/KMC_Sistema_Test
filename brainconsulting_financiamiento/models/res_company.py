from odoo import fields, models, api

class ResCompany(models.Model):
    _inherit = "res.company"

    account_haber_interes = fields.Many2one(
        'account.account',
        string="Cuenta de Haber - Intereses",
        domain="[('user_type_id.type', '=', 'payable')]"
    )
    account_haber_capital = fields.Many2one(
        'account.account',
        string="Cuenta de Haber - Capital",
        domain="[('user_type_id.type', '=', 'payable')]"
    )
