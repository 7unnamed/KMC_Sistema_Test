# -*- coding:utf-8 -*-

from odoo import api, fields, models, tools


class HrPayslipAFP(models.Model):
    _name = 'hr.payslip.afp'
    _description = 'Planilla AFP'

    code = fields.Char(string='AFP')
    comision_flujo = fields.Float(string='Comisión sobre flujo (%)')
    comision_saldo = fields.Float(string='Comisión sobre saldo (%)')
    prima_seguro = fields.Float(string='Prima de Seguros (%)')
    aporte_obligatorio = fields.Float(string='Aporte Obligatorio (%)')
    remu_max_asegurable = fields.Float(string='Remuneración Máxima Asegurable (S/.)')
    payslip_id = fields.Many2one(
        comodel_name='hr.payslip',
        string='Planilla',
    )
