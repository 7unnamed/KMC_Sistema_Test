# -*- coding: utf-8 -*-

from odoo import api, models, fields


class Utilidad(models.Model):
    _inherit = 'utilidad'

    def get_retjud(self):
        return 0 if not self.employee_id.retjudp else self.employee_id.retjudp_monto
