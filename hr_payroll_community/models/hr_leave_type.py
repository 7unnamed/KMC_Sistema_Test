# -*- coding: utf-8 -*-

from odoo import models, fields


class HrHolidaysType(models.Model):
    _inherit = 'hr.leave.type'

    vacaciones = fields.Boolean(string='Vacaciones')
    considerar_adelanto_quincena = fields.Boolean(string='Considerar para adelanto quincena')
    ignorar_dias_trabajados = fields.Boolean(string='Ignorar dias trabajados planilla')
