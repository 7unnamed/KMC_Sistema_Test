from odoo import api, fields, models, _


class AccountAccount(models.Model):
    _inherit = "account.account"
    
    has_target_account = fields.Boolean(string='Tiene cta. destino', default=False)
    debit_target_account_id = fields.Many2one('account.account', string='Cta. destino Debe')
    credit_target_account_id = fields.Many2one('account.account', string='Cta. detino Haber')
