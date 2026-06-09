from odoo import models, fields, api
from odoo import models, fields, api
import pytz
from datetime import datetime

class Attendance(models.Model):
    _inherit = 'hr.attendance'

    worked_days = fields.Float(string='Días Trabajados', compute='_compute_worked_days', store=True)

    @api.model
    def _get_timezone(self):
        return 'America/Lima'

    check_in = fields.Datetime(default=lambda self: datetime.now(pytz.timezone(self._get_timezone())).strftime('%Y-%m-%d %H:%M:%S'))
    check_out = fields.Datetime(default=lambda self: datetime.now(pytz.timezone(self._get_timezone())).strftime('%Y-%m-%d %H:%M:%S'))

    @api.depends('check_in', 'check_out')
    def _compute_worked_days(self):
        for attendance in self:
            if attendance.check_in and attendance.check_out:
                delta = attendance.check_out - attendance.check_in
                attendance.worked_days = round(delta.days + (delta.seconds / 3600) / 8)
            else:
                attendance.worked_days = 0.0
