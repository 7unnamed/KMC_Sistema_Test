# -*- coding:utf-8 -*-

from odoo import api, fields, models, tools


class HrPayslipHistorico(models.Model):
    _name = 'hr.payslip.historico'
    _description = 'Planilla histórica'

    name = fields.Char(string='Descripción')
    code = fields.Char(string='Código')
    mes5_anterior = fields.Float(string='Anterior 5 meses')
    mes4_anterior = fields.Float(string='Anterior 4 meses')
    mes3_anterior = fields.Float(string='Anterior 3 meses')
    mes2_anterior = fields.Float(string='Anterior 2 meses')
    mes1_anterior = fields.Float(string='Anterior 1 meses')
    mes_presente = fields.Float(string='Presente mes')
    total = fields.Float(string='Total')
    promedio = fields.Float(string='Promedio')
    salary_rule_id = fields.Many2one(
        comodel_name='hr.salary.rule',
        string='Regla salarial',
    )
    payslip_id = fields.Many2one(
        comodel_name='hr.payslip',
        string='Planilla',
    )
