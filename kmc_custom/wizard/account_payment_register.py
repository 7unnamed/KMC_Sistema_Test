# -*- coding: utf-8 -*-

from odoo import models, fields
from odoo.exceptions import UserError


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    kmc_forma_pago = fields.Selection(selection=[
        ('yape', 'Yape'),
        ('transferencia', 'Transferencia'),
        ('pos', 'POS'),
        ('niubiz', 'Niubiz'),
    ],
        string='Forma de pago',
    )

    def _create_payment_vals_from_wizard(self):
        res = super(AccountPaymentRegister, self)._create_payment_vals_from_wizard()
        res['kmc_forma_pago'] = self.kmc_forma_pago
        return res