# -*- coding: utf-8 -*-

from odoo import fields, models, api


class CategoriaEscalaSalarial(models.Model):
    _name = 'categoria.escala.salarial'
    _order = 'sequence, id'

    name = fields.Char(string='Categoría')
    escala = fields.Char(string='Escala')
    rango_inicial = fields.Float(string='Rango Inicial')
    rango_final = fields.Float(string='Rango Final')
    sequence = fields.Integer(
        string='Secuencia',
        index=True,
        default=10,
    )
    active = fields.Boolean(
        string='Activo',
        default=True,
    )
