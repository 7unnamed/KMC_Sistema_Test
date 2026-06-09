from odoo import models, fields, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    constancia_retencion = fields.Char(
        string="Constancia Retención",
        compute='_compute_constancia_retencion',
        store=True
    )

    @api.depends('payment_id')
    def _compute_constancia_retencion(self):
        payments = self.env['account.payment'].search_read(
            [('move_id', 'in', self.ids)], ['move_id', 'constancia_retencion']
        )
        payment_map = {payment['move_id'][0]: payment['constancia_retencion'] for payment in payments}

        for move in self:
            move.constancia_retencion = payment_map.get(move.id, '')