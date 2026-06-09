# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class HrContractOvertime(models.Model):
    _inherit = 'hr.contract'

    over_hour = fields.Monetary(string = 'Pago por hora',compute="_calcula_hora_dias", store=True)
    over_day = fields.Monetary(string = 'Pago Diario', compute="_calcula_hora_dias", store=True)
    
    @api.depends('wage')
    def _calcula_hora_dias(self):
        for contract in self:
            if contract.wage:
                contract.over_day = contract.wage / 30
                contract.over_hour =( contract.wage / 30)/8

