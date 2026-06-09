# -*- coding: utf-8 -*-

from odoo import api, fields, models


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    @api.depends('distribucion_move_ids')
    def _compute_distribucion_move_count(self):
        for record in self:
            record.distribucion_move_count = len(record.distribucion_move_ids)

    distribucion_move_ids = fields.Many2many(
        comodel_name='account.move',
        relation='account_payment_distribucion_move_rel',
        string='Distribución de movimientos',
    )
    distribucion_move_count = fields.Integer(
        string="# Distribuciones",
        compute="_compute_distribucion_move_count",
    )
    amount_utilizado = fields.Monetary(string='Utilizado')
    retencion_serie = fields.Char(
        string='Serie retención'
    )
    retencion_correlativo = fields.Char(
        string='Número retención'
    )
    retencion_fecha = fields.Date(
        string='Fecha retención'
    )

    def compute_amount_residual(self):
        for move_payment in self:
            amount_residual = move_payment.account_payable_or_receivable.amount_residual_currency
            move_payment.amount_residual = abs(amount_residual) - move_payment.amount_utilizado

    def button_open_distribuciones(self):
        action = {
            'name': "Distribuciones de pago",
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'context': {'create': False},
        }
        if len(self.reconciled_invoice_ids) == 1:
            action.update({
                'view_mode': 'form',
                'res_id': self.distribucion_move_ids.id,
            })
        else:
            action.update({
                'view_mode': 'list,form',
                'domain': [('id', 'in', self.distribucion_move_ids.ids)],
            })
        return action

    def write(self, vals):
        partner_type = self._context.get('default_partner_type', False)
        if 'partner_type' in vals and partner_type:
            vals['partner_type'] = partner_type
        return super(AccountPayment, self).write(vals)