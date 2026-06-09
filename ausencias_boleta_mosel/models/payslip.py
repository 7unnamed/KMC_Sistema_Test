from odoo import models, fields, api


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'
    # TODO: ya migre todo esto a hr_payroll_community, ver si se borra al desinstalarlo
    paid_leave_days = fields.Float(compute='_compute_leave_days', store=True, string="Ausencias Pagados")
    unpaid_leave_days = fields.Float(compute='_compute_leave_days', store=True, string="Ausencias No Pagadas")

    @api.depends('employee_id', 'date_from', 'date_to')
    def _compute_leave_days(self):
        for payslip in self:
            leave_types = self.env['hr.leave.type'].search([])
            paid_leave_days = 0.0
            unpaid_leave_days = 0.0
            for leave_type in leave_types:
                leaves = self.env['hr.leave'].search([
                    ('employee_id', '=', payslip.employee_id.id),
                    ('date_from', '<=', payslip.date_to),
                    ('date_to', '>=', payslip.date_from),
                    ('holiday_status_id', '=', leave_type.id)
                ])
                for leave in leaves:
                    delta = leave.date_to - leave.date_from
                    if leave.holiday_status_id.unpaid:
                        unpaid_leave_days += delta.days + 1
                    else:
                        paid_leave_days += delta.days + 1

            payslip.paid_leave_days = paid_leave_days
            payslip.unpaid_leave_days = unpaid_leave_days
