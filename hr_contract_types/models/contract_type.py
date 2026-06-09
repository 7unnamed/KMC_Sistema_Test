# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ContractType(models.Model):
    _name = 'hr.contract.type'
    _description = 'Tipo de Contrato'
    _order = 'sequence, id'

    name = fields.Char(string='Nombre', required=True, help="Tipo de Contrato")
    sequence = fields.Integer( default=10)


class ContractInherit(models.Model):
    _inherit = 'hr.contract'


    PAGO_COLABORADOR = [
        ('PLANILLA', 'PLANILLA'),
        ('RECIBOS POR HONORARIOS', 'RECIBOS POR HONORARIOS'),
        ('SUBVENCION ECONOMICA', 'SUBVENCION ECONOMICA'),
    ]

    type_id = fields.Many2one('hr.contract.type', string="Tipo de Contrato",
                              required=True, help="Tipo de Contrato",
                              default=lambda self: self.env['hr.contract.type'].search([], limit=1))
    planilla_recibo = fields.Selection(PAGO_COLABORADOR, 'Forma Remuneración')
