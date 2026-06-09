# -*- coding: utf-8 -*-

from odoo import fields, models, api


class EscalaVariable(models.Model):
    _name = 'escala.variable'
    _order = 'sequence, id'

    name = fields.Char(string='Escala')
    monto = fields.Float(string='Monto')
    sequence = fields.Integer(
        string='Secuencia',
        index=True,
        default=10,
    )
    active = fields.Boolean(
        string='Activo',
        default=True,
    )
