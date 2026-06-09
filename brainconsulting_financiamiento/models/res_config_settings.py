from odoo import fields, models

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    account_haber_interes = fields.Many2one(
        'account.account',
        related="company_id.account_haber_interes",
        string="Cuenta de Haber - Intereses",
        readonly=False,
        domain="[('user_type_id.type', '=', 'payable')]"
    )
    account_haber_capital = fields.Many2one(
        'account.account',
        related="company_id.account_haber_capital",
        string="Cuenta de Haber - Capital",
        readonly=False,
        domain="[('user_type_id.type', '=', 'payable')]"
    )
