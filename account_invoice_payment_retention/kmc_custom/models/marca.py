# -*- coding: utf-8 -*-

from odoo import fields, models


class Marca(models.Model):
    _name = "marca"

    name = fields.Char(string='Nombre')
    codigo = fields.Char(string='Código')
    active = fields.Boolean(string='Activo', default=True)
