# -*- coding: utf-8 -*-

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api
from odoo.exceptions import UserError


class SalaryAdvanceWizard(models.TransientModel):
    _name = 'salary.advance.wizard'
    _description = 'Asistente de Carga'

    employee_ids = fields.Many2many(
        comodel_name='hr.employee',
        string='Colaboradores',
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
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.user.company_id.currency_id,
    )
    tipo = fields.Selection(selection=[
        ('configuracion', 'Según configuración por usuario'),
        ('personalizada', 'Personalizada'),
    ], string='Tipo', default='configuracion')
    es_adelanto_quincena = fields.Boolean(string='Es adelanto quincena')
    es_adelanto_vacaciones = fields.Boolean(string='Es adelanto vacaciones')
    es_adelanto_gratificacion = fields.Boolean(string='Es adelanto gratificacion')

    @api.onchange('tipo_importe')
    def _onchange_tipo_importe(self):
        if self.tipo_importe == 'porcentaje':
            self.importe_fijo = 0
        else:
            self.importe_por = 0

    @api.onchange('adelanto_id')
    def _onchange_adelanto_id(self):
        self.importe_fijo = 0
        self.importe_por = 0
        self.tipo = 'configuracion'
        if self.adelanto_id:
            self.es_adelanto_quincena = self.adelanto_id.id == self.env.ref('hr_payroll_community.tipo_adelanto_qui').id
            self.es_adelanto_vacaciones = self.adelanto_id.id == self.env.ref('hr_payroll_community.tipo_adelanto_vac').id
            self.es_adelanto_gratificacion = self.adelanto_id.id == self.env.ref('hr_payroll_community.tipo_adelanto_gra').id
        else:
            self.es_adelanto_quincena = False
            self.es_adelanto_vacaciones = False
            self.es_adelanto_gratificacion = False

    def create_salary_advances(self):
        data = []
        if self.es_adelanto_vacaciones or self.es_adelanto_gratificacion:
            if self.es_adelanto_vacaciones:
                for employee_id in self.employee_ids:
                    data.append({
                        'employee_id': employee_id.id,
                        'date': self.date,
                        'reason': self.reason,
                        'adelanto_id': self.adelanto_id.id,
                        'tipo_importe': 'fijo',
                        'importe_por': 0,
                        'importe_fijo': 0,
                        'es_adelanto_quincena': False,
                        'es_adelanto_vacaciones': True,
                        'es_adelanto_gratificacion': False,
                    })
            else:
                for employee_id in self.employee_ids:
                    data.append({
                        'employee_id': employee_id.id,
                        'date': self.date,
                        'reason': self.reason,
                        'adelanto_id': self.adelanto_id.id,
                        'tipo_importe': 'fijo',
                        'importe_por': 0,
                        'importe_fijo': 0,
                        'es_adelanto_quincena': False,
                        'es_adelanto_vacaciones': False,
                        'es_adelanto_gratificacion': True,
                    })
        else:
            if self.tipo == 'personalizada':
                if self.tipo_importe == 'porcentaje' and self.importe_por <= 0:
                    raise UserError('El importe (%) debe ser mayor a 0')
                if self.tipo_importe == 'fijo' and self.importe_fijo <= 0:
                    raise UserError('El importe (S/.) debe ser mayor a 0')

            for employee_id in self.employee_ids:
                tipo_importe = self.tipo_importe
                importe_por = self.importe_por
                importe_fijo = self.importe_fijo
                crear = True
                if self.es_adelanto_quincena and self.tipo == 'configuracion':
                    if employee_id.ade1qp or employee_id.ade1qm:
                        if employee_id.ade1qp:
                            tipo_importe = 'porcentaje'
                            importe_por = employee_id.ade1qp_monto
                            importe_fijo = 0
                        else:
                            tipo_importe = 'fijo'
                            importe_por = 0
                            importe_fijo = employee_id.ade1qm_monto
                    else:
                        crear = False
                if crear:
                    data.append({
                        'employee_id': employee_id.id,
                        'date': self.date,
                        'reason': self.reason,
                        'adelanto_id': self.adelanto_id.id,
                        'tipo_importe': tipo_importe,
                        'importe_por': importe_por,
                        'importe_fijo': importe_fijo,
                        'es_adelanto_quincena': self.es_adelanto_quincena,
                        'es_adelanto_vacaciones': False,
                    })

        salary_advance_ids = self.env['salary.advance'].create(data)
        if self.es_adelanto_gratificacion:
            for salary_advance_id in salary_advance_ids:
                salary_advance_id._onchange_datos_principales()
        else:
            for salary_advance_id in salary_advance_ids:
                salary_advance_id._onchange_datos_principales()
                salary_advance_id._onchange_importe_por()
                salary_advance_id._onchange_total()

        if self.es_adelanto_quincena:
            return self.env['ir.actions.act_window']._for_xml_id('hr_payroll_community.adelanto_quincena_open_action')
        return self.env['ir.actions.act_window']._for_xml_id('hr_payroll_community.action_my_salary_advance_request_approved')
