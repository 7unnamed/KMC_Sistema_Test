from odoo import models, fields, api


class Payslip(models.Model):
    _inherit = 'hr.payslip'
    # TODO: ya migre todo esto a hr_payroll_community, ver si se borra al desinstalarlo
    attendance_days = fields.Float(compute='_compute_attendance', string = 'Días Trab.', store=True)
    attendance_hours = fields.Float(compute='_compute_attendance', string = 'Horas Trab.', store=True)

    @api.depends('employee_id', 'date_from', 'date_to')
    def _compute_attendance(self):
        for payslip in self:
            attendance = self.env['hr.attendance'].search([
                ('employee_id', '=', payslip.employee_id.id),
                ('check_in', '>=', payslip.date_from),
                ('check_out', '<=', payslip.date_to)
            ])
            total_days = sum(attendance.mapped('worked_days'))
            total_hours = sum(attendance.mapped('worked_hours'))
            payslip.attendance_days = total_days
            payslip.attendance_hours = total_hours