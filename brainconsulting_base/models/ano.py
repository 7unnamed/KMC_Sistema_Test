# -*- coding: utf-8 -*-

from odoo import api, models, fields


class Ano(models.Model):
    _name = "ano"
    _order = 'sequence'

    name = fields.Char(string="Año")
    sequence = fields.Integer(
        string='Secuencia',
        default=10,
    )
