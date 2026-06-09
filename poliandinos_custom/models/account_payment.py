# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError


class AccountPayment(models.Model):
    _inherit = "account.payment"

    def default_aprobador_pago(self):
        user_id = self.env['res.users'].search([
            ('name', '=', 'Sandra Otarola')
        ])
        return user_id

    nombre_persona = fields.Many2one("res.partner", string="Nombre Persona")
    numero_operacion = fields.Char('N° Operación')
    motivo = fields.Char('Motivo')
    condicion = fields.Char('Condición')
    nro_orden_de_pago = fields.Char('N° Orden de Pago')
    aprobador_pago = fields.Many2one(
        'res.users',
        default=default_aprobador_pago,
    )

    @api.onchange('deuda_oc')
    def _onchange_deuda_oc(self):
        for record in self:
            record.amount = record.deuda_oc
