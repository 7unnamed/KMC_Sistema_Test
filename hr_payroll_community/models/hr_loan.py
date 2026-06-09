# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError, UserError


class HrLoan(models.Model):
    _name = 'hr.loan'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Préstamos"

    @api.model
    def default_get(self, field_list):
        result = super(HrLoan, self).default_get(field_list)
        if result.get('user_id'):
            ts_user_id = result['user_id']
        else:
            ts_user_id = self.env.context.get('user_id', self.env.user.id)
        result['employee_id'] = self.env['hr.employee'].search([('user_id', '=', ts_user_id)], limit=1).id
        return result

    @api.depends('loan_lines', 'loan_amount')
    def _compute_loan_amount(self):
        total_paid = 0.0
        for loan in self:
            for line in loan.loan_lines:
                if line.paid:
                    total_paid += line.amount
            balance_amount = loan.loan_amount - total_paid
            loan.total_amount = loan.loan_amount
            loan.balance_amount = balance_amount
            loan.total_paid_amount = total_paid

    name = fields.Char(string="Préstamo", default="/", readonly=True, help="Nro de Cuotas")
    date = fields.Date(string="Fecha",  help="Fecha")
    employee_id = fields.Many2one('hr.employee', string="Colaborador", required=True, help="Empleado")
    department_id = fields.Many2one('hr.department', related="employee_id.department_id", readonly=True,
                                    string="Area", help="Area")
    installment = fields.Integer(string="No de Cuotas", default=1, help="Nro de Cuotas")
    payment_date = fields.Date(string="Inicio de Dscto", required=True, default=fields.Date.today(), help="Date of "
                                                                                                             "the "
                                                                                                             "paymemt")
    loan_lines = fields.One2many('hr.loan.line', 'loan_id', string="Detalle de Préstamos", index=True)
    company_id = fields.Many2one('res.company', 'Company', readonly=True, help="Company",
                                 default=lambda self: self.env.user.company_id,
                                 states={'draft': [('readonly', False)]})
    currency_id = fields.Many2one('res.currency', string='Moneda', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    job_position = fields.Many2one('hr.job', related="employee_id.job_id", readonly=True, string="Cargo",
                                   help="Job position")
    loan_amount = fields.Float(string="Monto Préstamo", required=True, help="Loan amount")
    total_amount = fields.Float(string="Total Préstamos", store=True, readonly=True, compute='_compute_loan_amount',
                                help="Total loan amount")
    balance_amount = fields.Float(string="Saldo", store=True, compute='_compute_loan_amount', help="Balance amount")
    total_paid_amount = fields.Float(string="Total Préstamos pagado", store=True, compute='_compute_loan_amount',
                                     help="Total paid amount")
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('waiting_approval_1', 'Enviar'),
        ('approve', 'Aprobado'),
        ('refuse', 'Rechazado'),
        ('cancel', 'Cancelado'),
    ], string="Estado", default='draft', track_visibility='onchange', copy=False)
    otro_descuento_id = fields.Many2one(
        comodel_name='otro.descuento',
        string='Otro Descuento',
    )
    payment_id = fields.Many2one(
        comodel_name='account.payment',
        string='Pago',
    )

    @api.model
    def create(self, values):
        # loan_count = self.env['hr.loan'].search_count(
        #     [('employee_id', '=', values['employee_id']), ('state', '=', 'approve'),
        #      ('balance_amount', '!=', 0)])
        # if loan_count:
        #     raise ValidationError(_("El empleado ya tiene una cuota pendiente"))
        # else:
        #     values['name'] = self.env['ir.sequence'].get('hr.loan.seq') or ' '
        #     res = super(HrLoan, self).create(values)
        #     return res
        values['name'] = self.env['ir.sequence'].get('hr.loan.seq') or ' '
        return super(HrLoan, self).create(values)

    def compute_installment(self):
        """This automatically create the installment the employee need to pay to
        company based on payment start date and the no of installments.
            """
        for loan in self:
            loan.loan_lines.unlink()
            date_start = datetime.strptime(str(loan.payment_date), '%Y-%m-%d')
            amount = loan.loan_amount / loan.installment
            for i in range(1, loan.installment + 1):
                self.env['hr.loan.line'].create({
                    'date': date_start,
                    'amount': amount,
                    'employee_id': loan.employee_id.id,
                    'loan_id': loan.id})
                date_start = date_start + relativedelta(months=1)
            loan._compute_loan_amount()
        return True

    def action_refuse(self):
        return self.write({'state': 'refuse'})

    def action_submit(self):
        self.write({'state': 'waiting_approval_1'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_approve(self):
        for data in self:
            if not data.loan_lines:
                raise ValidationError(_("Por favor calcule la cuota"))
            else:
                self.write({'state': 'approve'})

    def unlink(self):
        for loan in self:
            if loan.state not in ('draft', 'cancel'):
                raise UserError(
                    'No puede eliminar un préstamo que no está en estado de borrador o cancelado')
        return super(HrLoan, self).unlink()

    def action_server_borrador_masivo(self):
        for loan in self:
            loan.write({'state': 'draft'})

    def generar_pago(self):
        if self.payment_id:
            raise UserError('Ya existe un pago para este préstamo.')
        data_total = []
        identification_type_id = self.env['l10n_latam.identification.type'].search([
            ('l10n_pe_vat_code', '=', '1')
        ], limit=1)
        for record in self:
            vat = record.employee_id.identification_id
            if not vat:
                raise UserError(
                    'El empleado {0} no tiene configurado el numero de documento'.format(record.employee_id.name))
            partner_id = record.env['res.partner'].search([
                ('vat', '=', vat),
            ])
            if len(partner_id) > 1:
                raise UserError('Existe más de 1 contacto con el número de documento {0}'.format(vat))
            if not partner_id:
                partner_id = record.env['res.partner'].create({
                    'name': record.employee_id.name,
                    'vat': record.employee_id.identification_id,
                    'type': 'contact',
                    'l10n_latam_identification_type_id': record.employee_id.identification_type_id.id if record.employee_id.identification_type_id else identification_type_id.id,
                })
            partner_id.bank_ids.unlink()
            for bank in record.employee_id.bank_account_ids:
                partner_id.bank_ids.create({
                    'acc_number': bank.acc_number,
                    'bank_id': bank.bank_id.id,
                    'partner_id': partner_id.id,
                    'currency_id': bank.currency_id.id,
                })
            amount = record.balance_amount
            if record.employee_id.renta_sunat == 'RENTA_4TA':
                tipo_pago = '2'
                account_id = record.env['account.account'].search([
                    ('code', '=', '424101')
                ])
            else:
                tipo_pago = '3'
                account_id = record.env['account.account'].search([
                    ('code', '=', '411101')
                ])
            data = {
                'payment_type': 'outbound',
                'partner_type': 'supplier',
                'partner_id': partner_id.id,
                'amount': amount if amount else 0.0,
                'date': fields.Date.context_today(self),
                'nota': record.name,
                'tipo_pago': tipo_pago,
            }
            if account_id:
                data['destination_account_id'] = account_id.id
            data_total.append(data)
        self.payment_id = self.env['account.payment'].create(data_total)
        return {
            'effect': {
                'type': 'rainbow_man',
                'message': 'El pago se creó satisfactoriamente.',
            }
        }

    def action_payment_open(self):
        view = self.env.ref('account.view_account_payment_form')
        return {
            'name': 'Pago',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'account.payment',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'res_id': self.payment_id.id,
        }


class InstallmentLine(models.Model):
    _name = "hr.loan.line"
    _description = "Cuotas Préstamo"

    date = fields.Date(string="Fecha Descuento", required=True)
    employee_id = fields.Many2one('hr.employee', string="Colaborador", help="Employee")
    amount = fields.Float(string="Monto", required=True, help="Amount")
    paid = fields.Boolean(string="Pagado", help="Paid")
    loan_id = fields.Many2one('hr.loan', string=" Préstamos.", help="Loan")
    payslip_id = fields.Many2one('hr.payslip', string="Boleta Ref.", help="Payslip")


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _compute_employee_loans(self):

        self.loan_count = self.env['hr.loan'].search_count([('employee_id', '=', self.id)])

    loan_count = fields.Integer(string="Préstamos", compute='_compute_employee_loans')
