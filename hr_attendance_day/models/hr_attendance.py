# Copyright (C) 2022 Trevi Software (https://trevi.et)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from xml.dom.minidom import ReadOnlySequentialNamedNodeMap
from pytz import timezone, utc

from odoo import api, fields, models


class HrAttendance(models.Model):
    _inherit = "hr.attendance"

    horas_programadas = fields.Float(string="Jornada Hrs.", ReadOnly=True, store=True)
    extras_25  = fields.Float(string="Hrs Extras 25%",ReadOnly=True, store=True)
    extras_35  = fields.Float(string="Hrs Extras 35%",ReadOnly=True, store=True)
    extras_100  = fields.Float(string="Hrs Extras 100%",ReadOnly=True, store=True)
    horas_extras = fields.Float(string="Total Horas Extras",ReadOnly=True, store=True)



    @api.onchange("employee_id")
    def _traer_contrato(self):
        for rec in self:
            rec.horas_programadas = rec.employee_id.contract_id.resource_calendar_id.hours_per_day

    @api.onchange("check_out")
    def _calcular_horas(self):
        for rec in self:
            if rec.worked_hours > rec.horas_programadas:
                rec.horas_extras = rec.worked_hours - rec.horas_programadas
                if rec.horas_extras >= 2 and rec.horas_extras < 3:
                    rec.extras_25 = rec.horas_extras
                
                if rec.horas_extras >= 3:
                    rec.extras_35 = rec.horas_extras - rec.extras_25 