from odoo import api, fields, models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    is_target_move_line = fields.Boolean(
        string='Es linea de destino', default=False, required=True)
