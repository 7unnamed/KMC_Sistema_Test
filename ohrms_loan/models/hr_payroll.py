# -*- coding: utf-8 -*-
import time
import babel
from odoo import models, fields, api, tools, _
from datetime import datetime


class HrPayslipInput(models.Model):
    _inherit = 'hr.payslip.input'

    loan_line_id = fields.Many2one('hr.loan.line', string="Cuotas  de Préstamo")


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    periodo_pago = fields.Char('Periodo')
    prestamo  = fields.Float(string='Prestamo')  

    @api.onchange('employee_id', 'date_from', 'date_to')
    def onchange_employee(self):
        if (not self.employee_id) or (not self.date_from) or (not self.date_to):
            return

        employee = self.employee_id
        date_from = self.date_from
        date_to = self.date_to
        contract_ids = []

        ttyme = datetime.fromtimestamp(time.mktime(time.strptime(str(date_from), "%Y-%m-%d")))
        locale = self.env.context.get('lang') or 'es_PE'
        self.name = _('BOLETA DE PAGO %s DE %s') % (
            employee.name, tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale)).upper())
        self.periodo_pago = tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale)).upper()
        self.company_id = employee.company_id

        if not self.env.context.get('contract') or not self.contract_id:
            contract_ids = self.get_contract(employee, date_from, date_to)
            if not contract_ids:
                return
            self.contract_id = self.env['hr.contract'].browse(contract_ids[0])

        if not self.contract_id.struct_id:
            return
        self.struct_id = self.contract_id.struct_id

    def compute_sheet(self):
        # Aplicar upper al name
        for record in self:
            for employee in record.employee_id:
                date_from = record.date_from
                date_to = record.date_to

                lon_obj_2 = record.env['hr.loan'].search([
                    ('employee_id', '=', employee.id),
                    ('state', '=', 'approve'),
                    ('date', '>=', date_from),
                    ('date', '<=', date_to)
                ])
                record.prestamo = lon_obj_2.loan_amount

                ttyme = fields.Date.from_string(date_from)

                # Corregir upper en el name
                record.name = _('BOLETA DE PAGO %s DE %s') % (
                    employee.name.upper(), fields.Date.to_string(ttyme).upper())
                record.periodo_pago = fields.Date.to_string(ttyme).upper()

                # Realiza los cálculos y asignaciones adicionales del método compute_sheet original
                super(HrPayslip, record).compute_sheet()

    def get_inputs(self, contract_ids, date_from, date_to):
        """This Compute the other inputs to employee payslip.
                           """
        res = super(HrPayslip, self).get_inputs(contract_ids, date_from, date_to)
        contract_obj = self.env['hr.contract']
        emp_id = contract_obj.browse(contract_ids[0].id).employee_id
        lon_obj = self.env['hr.loan'].search([('employee_id', '=', emp_id.id), ('state', '=', 'approve')])

        for loan in lon_obj:
            for loan_line in loan.loan_lines:
                if date_from <= loan_line.date <= date_to and not loan_line.paid:
                    for result in res:
                        if result.get('code') == 'LO':
                            result['amount'] = loan_line.amount
                            result['loan_line_id'] = loan_line.id
        return res

    def action_payslip_done(self):
        for line in self.input_line_ids:
            if line.loan_line_id:
                line.loan_line_id.paid = True
                line.loan_line_id.loan_id._compute_loan_amount()
        return super(HrPayslip, self).action_payslip_done()
