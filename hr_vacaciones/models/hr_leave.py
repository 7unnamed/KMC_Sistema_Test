# -*- coding: utf-8 -*-

from odoo import api, fields, models


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    vacaciones_acumuladas = fields.Many2many(
        comodel_name='hr.vacaciones.acumulada',
        string='Vacaciones Acumuladas',
    )
    contract_id = fields.Many2one(
        comodel_name='hr.contract',
        string="Contrato",
        related="employee_id.contract_id",
    )

    def _get_number_of_days(self, date_from, date_to, employee_id):
        res = super(HrLeave, self)._get_number_of_days(date_from, date_to, employee_id)
        if 'days' in res:
            res['days'] = (date_to - date_from).days + 1
        return res
