# -*- coding: utf-8 -*-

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

    @api.onchange('tipo_importe')
    def _onchange_tipo_importe(self):
        if self.tipo_importe == 'porcentaje':
            self.importe_fijo = 0
        else:
            self.importe_por = 0

    def create_salary_advances(self):
        if self.tipo_importe == 'porcentaje' and self.importe_por <= 0:
            raise UserError('El importe (%) debe ser mayor a 0')
        if self.tipo_importe == 'fijo' and self.importe_fijo <= 0:
            raise UserError('El importe (S/.) debe ser mayor a 0')

        data = []
        for employee_id in self.employee_ids:
            data.append({
                'employee_id': employee_id.id,
                'date': self.date,
                'reason': self.reason,
                'adelanto_id': self.adelanto_id.id,
                'tipo_importe': self.tipo_importe,
                'importe_por': self.importe_por,
                'importe_fijo': self.importe_fijo,
            })

        salary_advance_ids = self.env['salary.advance'].create(data)
        for salary_advance_id in salary_advance_ids:
            salary_advance_id._onchange_employee_id()
            salary_advance_id._onchange_ausencias()
            salary_advance_id._onchange_date()
            salary_advance_id._onchange_importe_por()
            salary_advance_id._onchange_total()

        return {
            'name': 'Adelantos de Sueldos',
            'view_mode': 'tree,form',
            'res_model': 'salary.advance',
            'type': 'ir.actions.act_window',
            'target': 'main',
        }
