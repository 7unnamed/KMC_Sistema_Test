# -*- coding: utf-8 -*-

from odoo import models, fields, api


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    retencion_serie = fields.Char(
        string='Serie retención'
    )
    retencion_correlativo = fields.Char(
        string='Número retención'
    )
    retencion_fecha = fields.Date(
        string='Fecha retención'
    )
    # percepcion_serie = fields.Char(
    #     string='Serie percepción'
    # )
    # percepcion_correlativo = fields.Char(
    #     string='Número percepción'
    # )
    kmc_forma_pago = fields.Selection(selection=[
        ('yape', 'Yape'),
        ('transferencia', 'Transferencia'),
        ('pos', 'POS'),
        ('niubiz', 'Niubiz'),
    ],
        string='Forma de pago',
    )

    def pre_aprobar_masivo(self):
        for record in self.filtered(lambda o: o.state == 'draft'):
            record.button_payment_post_first()
