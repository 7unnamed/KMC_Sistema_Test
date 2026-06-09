# Copyright 2019 Ecosoft Co., Ltd (http://ecosoft.co.th/)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)
from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    porcentaje = fields.Float(string="Porcentaje de Pago", default="100")


    @api.onchange("porcentaje")
    def _update_monto(self):
        for rec in self:
            if rec.porcentaje > 0.00:
                rec.amount =  rec.amount * (rec.porcentaje / 100)
            if rec.porcentaje > 100:
              raise UserError("Error: Porcentaje > 100%")


