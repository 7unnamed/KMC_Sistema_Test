# -*- coding: utf-8 -*-

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api
from odoo.exceptions import UserError


class SalaryAdvance(models.Model):
    _name = "salary.advance"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Adelanto de Sueldo"

    name = fields.Char(
        string='Adelanto',
        default='ADE/',
    )
    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Colaborador',
    )
    date = fields.Date(
        string='Fecha',
        default=fields.Date.context_today,
    )
    reason = fields.Text(string='Motivo')
    adelanto_id = fields.Many2one(
        comodel_name='tipo.adelanto',
        string='Tipo de adelanto',
    )
    tipo_importe = fields.Selection([
        ('porcentaje', 'Porcentaje'),
        ('fijo', 'Monto fijo'),
    ], string='Tipo importe', default='porcentaje')
    importe_por = fields.Float(string='Importe (%)')
    importe_fijo = fields.Monetary(string='Importe (S/.)')
    bono_destaque = fields.Monetary(string='Bono Destaque')
    total = fields.Monetary(string='Total')
    contract_id = fields.Many2one(
        comodel_name='hr.contract',
        string='Contrato',
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.user.company_id.currency_id,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.user.company_id,
    )
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('submit', 'Registrado'),
        ('approve', 'Aprobado RRHH'),
        ('cancel', 'Cancelado'),
        ('reject', 'Rechazado')
    ], string='Estado', default='draft', track_visibility='onchange')
    periodo = fields.Selection([
        ('primera_quincena', 'Primera quincena'),
        ('segunda_quincena', 'Segunda quincena'),
    ], string='Periodo')
    dias_ausencias = fields.Integer(string='Días de ausencias')
    horas_ausencias = fields.Float(string='Horas de ausencias')

    @api.onchange('date', 'employee_id')
    def _onchange_ausencias(self):
        self.dias_ausencias = 0
        self.horas_ausencias = 0
        if self.date and self.employee_id:
            inicio_mes = self.date.replace(day=1)
            fin_mes = inicio_mes + relativedelta(months=1, days=-1)
            leave_ids = self.env['hr.leave'].search([
                ('employee_id', '=', self.employee_id.id),
                ('state', '=', 'validate'),
                ('date_from', '>=', inicio_mes),
                ('date_to', '<=', fin_mes)
            ])
            self.dias_ausencias = sum(leave_ids.mapped('number_of_days_display'))
            self.horas_ausencias = sum(leave_ids.mapped('number_of_hours_display'))

    @api.onchange('date')
    def _onchange_date(self):
        if self.date:
            if self.date.day <= 15:
                self.periodo = 'primera_quincena'
            else:
                self.periodo = 'segunda_quincena'

    @api.onchange('tipo_importe')
    def _onchange_tipo_importe(self):
        self.importe_fijo = 0
        if self.tipo_importe == 'fijo':
            self.importe_por = 0

    @api.onchange('importe_por')
    def _onchange_importe_por(self):
        if self.tipo_importe == 'porcentaje':
            self.importe_fijo = 0
            if self.importe_por and self.contract_id:
                self.importe_fijo = self.contract_id.wage * self.importe_por / 100

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        self.contract_id = False
        if self.employee_id:
            self.contract_id = self.employee_id.contract_id
            self.bono_destaque = self.employee_id.bono_destaque
        self._onchange_importe_por()

    @api.onchange('importe_fijo', 'bono_destaque')
    def _onchange_total(self):
        self.total = self.importe_fijo + self.bono_destaque

    def submit_to_manager(self):
        self.revisar_campos()
        self.state = 'submit'

    def cancel(self):
        self.state = 'cancel'

    def reject(self):
        self.state = 'reject'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].get('salary.advance.seq') or ' '
        return super(SalaryAdvance, self).create(vals_list)

    def approve_request(self):
        for record in self:
            record.revisar_campos()
            record.state = 'approve'

    def revisar_campos(self):
        if self.importe_fijo <= 0:
            raise UserError('El importe del adelanto del sueldo debe ser mayor a cero.')
        if self.total <= 0:
            raise UserError('El monto total del adelanto de sueldo debe ser mayor a cero.')
        inicio_mes = self.date.replace(day=1)
        fin_mes = inicio_mes + relativedelta(months=1, days=-1)
        advance_ids = self.env['salary.advance'].search([
            ('employee_id', '=', self.employee_id.id),
            ('state', '=', 'approve'),
            ('date', '>=', inicio_mes),
            ('date', '<=', fin_mes),
        ])
        total_adelanto_mes = sum(advance_ids.mapped('total'))
        if total_adelanto_mes > self.employee_id.contract_id.wage:
            raise UserError("El monto total de adelantos de sueldo del mes no puede ser mayor al sueldo del colaborador.")
        payslip_id = self.env['hr.payslip'].search([
            ('employee_id', '=', self.employee_id.id),
            ('state', '=', 'done'),
            ('date_from', '<=', self.date),
            ('date_to', '>=', self.date)
        ])
        if payslip_id:
            raise UserError("No se puede procesar este adelanto de sueldo debido a que la planilla de este mes ya esta cerrada.")
