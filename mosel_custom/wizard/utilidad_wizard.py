# -*- coding: utf-8 -*-


from odoo import models, fields


class UtilidadWizard(models.TransientModel):
    _inherit = "utilidad.wizard"

    def get_tasa_impuesto_renta(self, employee_id):
        return employee_id.tasa_impuesto_renta
