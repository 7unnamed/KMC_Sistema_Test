from datetime import date, datetime, timedelta
from odoo.fields import Date


from odoo import models, fields,api

class AccountMove(models.Model):
    _inherit = "account.move"

    state_display = fields.Selection(
        selection=[
            ("draft", "Borrador"),
            ("posted", "Publicado"),
            ("cancel", "Anulado"),
            ("first_approve", "Pre-Aprobado"),
            ("second_approve", "Aprobado"),
            ("tree_approve", "Conciliado BN"),
        ],
        string="Estado (Visual)",
        compute="_compute_state_display",
        store=False
    )

    @api.depends("state")
    def _compute_state_display(self):
        """ Mantiene los valores originales, pero cambia la etiqueta 'Cancel' a 'Anulado' """
        for record in self:
            if record.state == "cancel":
                record.state_display = "cancel"
            else:
                record.state_display = record.state


    payment_state = fields.Selection(
        selection_add=[('cancel', 'Anulado')],
        compute="_compute_payment_state",
        store=True
    )
    dias_por_vencer = fields.Char(
        string="Días por vencer",
        compute="_compute_dias_por_vencer",
    )

    status_vencimiento = fields.Selection(
        [('vencido', 'VENCIDO'), ('no_vencido', 'NO VENCIDO')],
        string="Status Vencimiento",
        compute="_compute_status_vencimiento",
        store=True
    )

    @api.depends('invoice_date_due')
    def _compute_dias_por_vencer(self):
        """ Calcula los días restantes para vencer o días vencidos """
        today = Date.context_today(self) + timedelta(hours=5)
        for record in self:
            if record.invoice_date_due:
                dias = (record.invoice_date_due - today).days
                if dias < 0:
                    record.dias_por_vencer = f"{abs(dias)} días vencido"
                else:
                    record.dias_por_vencer = f"{dias} días por vencer"
            else:
                record.dias_por_vencer = "Sin fecha de vencimiento"

    @api.model
    def _cron_actualizar_status_vencimiento(self):
        facturas = self.search([
            ('invoice_date_due', '!=', False),
            ('state', '=', 'posted'),
            ('payment_state', '!=', 'paid')
        ])
        facturas._compute_status_vencimiento()

    @api.depends('dias_por_vencer')
    def _compute_status_vencimiento(self):
        """ Determina si la factura está vencida o no """
        for record in self:
            if record.dias_por_vencer and "días vencido" in record.dias_por_vencer:
                record.status_vencimiento = 'vencido'
            else:
                record.status_vencimiento = 'no_vencido'

    # @api.depends('invoice_date_due')
    # def _compute_dias_por_vencer(self):
    #     today = date.today()
    #     for record in self:
    #         if record.invoice_date_due:
    #             dias = (record.invoice_date_due - today).days
    #             if dias < 0:
    #                 record.dias_por_vencer = f"{abs(dias)} días vencido"
    #             else:
    #                 record.dias_por_vencer = f"{dias} días por vencer"
    #         else:
    #             record.dias_por_vencer = "Sin fecha de vencimiento"

    # @api.depends('invoice_date_due')
    # def _compute_status_vencimiento(self):
    #     today = Date.context_today(self) + timedelta(hours=5)
    #     for record in self:
    #         if record.invoice_date_due:
    #             dias = (record.invoice_date_due - today).days
    #             record.status_vencimiento = 'vencido' if dias <= 0 else 'no_vencido'
    #         else:
    #             record.status_vencimiento = 'no_vencido'

    percent_paid = fields.Float(string='% Cobrado', compute='_compute_percent_paid', store=True)
    currency_amounts = fields.Char(string="Importes en Monedas", compute="_compute_currency_amounts")

    @api.depends('amount_total', 'amount_residual', 'state')
    def _compute_percent_paid(self):
        for move in self:
            if move.amount_total > 0:
                move.percent_paid = ((move.amount_total - move.amount_residual) / move.amount_total) * 100
            else:
                move.percent_paid = 0.0

    @api.depends('amount_total', 'currency_id')
    def _compute_currency_amounts(self):
        for move in self:
            if move.currency_id:
                move.currency_amounts = f"{move.currency_id.symbol} {move.amount_total}"
            else:
                move.currency_amounts = f"{move.amount_total} PEN"

    @api.depends('state')
    def _compute_payment_state(self):
        """ Computa payment_state basado en state """
        for record in self:
            if record.state == 'cancel':
                record.payment_state = 'cancel'

    @api.onchange('state')
    def _onchange_state(self):
        """ Si state es 'cancel', también actualiza payment_state en la UI """
        if self.state == 'cancel':
            self.payment_state = 'cancel'

    def write(self, vals):
        """ Fuerza la actualización de payment_state al escribir en state """
        res = super(AccountMove, self).write(vals)
        if 'state' in vals and vals['state'] == 'cancel':
            self.sudo().write({'payment_state': 'cancel'})
        return res


    def action_update_payment_state(self):
        """ Actualiza payment_state a 'cancel' donde state_display es 'cancel' """
        moves = self.search([('state', '=', 'cancel')])
        moves.write({'payment_state': 'cancel'})
