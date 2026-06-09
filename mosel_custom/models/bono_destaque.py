# -*- coding: utf-8 -*-

from odoo import api, fields, models


class BonoDestaque(models.Model):
    _name = 'bono.destaque'

    name = fields.Many2one(
        comodel_name='hr.employee',
        string='Empleado',
    )
    fecha = fields.Date(string='Fecha')
    monto = fields.Float(string='Monto')
