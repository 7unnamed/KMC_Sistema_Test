# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.depends('move_type', 'line_ids.amount_residual')
    def _compute_payments_widget_reconciled_info(self):
        super(AccountMove, self)._compute_payments_widget_reconciled_info()
        for move in self:
            diario_pago = False
            if move.move_type == 'in_invoice' and move.invoice_payments_widget != 'false':
                if 'content' in move.invoice_payments_widget:
                    pagos = eval(move.invoice_payments_widget.replace('false', 'False').replace('null', 'False'))
                    diario_pago = pagos.get('content')[0].get('journal_name')
            move.diario_pago = diario_pago

    permiso_fch_pasada = fields.Boolean(string='Permiso fecha pasada')
    diario_pago = fields.Char(
        string='Diario pago',
        compute='_compute_payments_widget_reconciled_info',
    )

    def action_post(self):
        for record in self:
            if record.move_type == 'in_invoice':
                if not record.date:
                    raise UserError('El campo "Fecha contable" es obligatorio')
                mes_actual = fields.Date.context_today(self).month
                mes_factura = record.date.month
                if mes_actual != mes_factura and not record.permiso_fch_pasada:
                    raise UserError('No puede validar facturas que no sean del mes en curso.')
        return super(AccountMove, self).action_post()

    def confirmacion_fuera_fecha(self):
        for record in self:
            record.permiso_fch_pasada = True


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    sub_partida_id = fields.Many2one(
        comodel_name='account.budget.post',
        string='Partida',
    )
