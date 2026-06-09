# -*- coding: utf-8 -*-

from odoo import fields, models


class Linea(models.Model):
    _name = "linea"

    name = fields.Char(string='Nombre')
    codigo = fields.Char(string='Código')
    active = fields.Boolean(string='Activo', default=True)
