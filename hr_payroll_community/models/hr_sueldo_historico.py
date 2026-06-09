# -*- coding: utf-8 -*-

from odoo import api, fields, models


class HrSueldoHistorico(models.Model):
    _name = 'hr.sueldo.historico'
    _description = 'Sueldo histórico'
    _order = 'fecha_inicio desc'

    fecha_inicio = fields.Date(string='Fecha inicio')
    fecha_fin = fields.Date(string='Fecha fin')
    sueldo = fields.Monetary(string='Sueldo')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
    )
    contract_id = fields.Many2one(
        comodel_name='hr.contract',
        string='Contratos',
    )
