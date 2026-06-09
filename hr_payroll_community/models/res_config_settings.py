# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    inicio_planilla = fields.Integer(string='Inicio', config_parameter='inicio_planilla')
    fin_planilla = fields.Integer(string='Fin', config_parameter='fin_planilla')
    tipo_rem_variable = fields.Selection(selection=[
        ('linea', 'Por línea de histórico'),
        ('regla', 'Por regla salarial'),
    ], string='Fin', config_parameter='tipo_rem_variable')
    rem_variable_id = fields.Many2one(
        comodel_name='hr.salary.rule',
        related="company_id.rem_variable_id",
        string='Regla salarial',
        readonly=False,
    )
    module_account_accountant = fields.Boolean(string='Account Accountant')
    module_l10n_fr_hr_payroll = fields.Boolean(string='French Payroll')
    module_l10n_be_hr_payroll = fields.Boolean(string='Belgium Payroll')
    module_l10n_in_hr_payroll = fields.Boolean(string='Indian Payroll')
    calculo_horas_extra = fields.Selection([
        ('sexagesimal', 'Sexagesimal'),
        ('centesimal', 'Centesimal'),
    ], 'Cálculo de horas extras', config_parameter='calculo_horas_extra', default='sexagesimal')
    incluir_af = fields.Boolean(
        string='Incluir Asignación Familiar',
        config_parameter='incluir_af'
    )
    asignacion_familiar = fields.Float(string='Asignación Familiar', default='102.50', config_parameter='asignacion_familiar')
