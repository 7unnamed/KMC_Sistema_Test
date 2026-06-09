from odoo.exceptions import UserError
from odoo import api, fields, models, _


class AccountMove(models.Model):
    _inherit = "account.move"

    def _post(self, soft=True):
        for move in self:
            move._create_target_move_lines()
        res = super(AccountMove, self)._post(soft=soft)
        return res

    def _create_target_move_lines(self):
        self.ensure_one()
        for l in self.line_ids.filtered(lambda r: r.account_id.has_target_account == True and (r.debit + r.credit) != 0):
            line_data = {
                'name': l.name,
                'ref': self.name,
                'partner_id': l.partner_id and l.partner_id.id or False,
                'currency_id': l.currency_id and l.currency_id.id or False,
                'is_target_move_line': True,
            }
            debit_data = dict(line_data)
            credit_data = dict(line_data)

            if l.debit != False:
                debit_data.update(
                    account_id=l.account_id.debit_target_account_id.id,
                    debit=l.debit,
                    credit=False,
                    amount_currency=l.amount_currency,
                )
                credit_data.update(
                    account_id=l.account_id.credit_target_account_id.id,
                    debit=False,
                    credit=l.debit,
                    amount_currency=l.amount_currency * -1.0,
                )
            else:
                debit_data.update(
                    account_id=l.account_id.debit_target_account_id.id,
                    debit=False,
                    credit=l.credit,
                    amount_currency=l.amount_currency,
                )
                credit_data.update(
                    account_id=l.account_id.credit_target_account_id.id,
                    debit=l.credit,
                    credit=False,
                    amount_currency=l.amount_currency * -1.0,
                )
            l.move_id.line_ids = [(0, 0, debit_data), (0, 0, credit_data)]
            
    def button_cancel(self):
        super(AccountMove, self).button_cancel()
        self.line_ids.filtered(lambda l: l.is_target_move_line).unlink()
    
    def button_draft(self):
        super(AccountMove, self).button_draft()
        self.line_ids.filtered(lambda l: l.is_target_move_line).unlink()