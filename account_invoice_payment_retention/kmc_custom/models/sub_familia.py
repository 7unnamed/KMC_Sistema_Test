# -*- coding: utf-8 -*-

from odoo import fields, models


class SubFamilia(models.Model):
    _name = "sub.familia"

    name = fields.Char(string='Nombre')
    codigo = fields.Char(string='Código')
    active = fields.Boolean(string='Activo', default=True)
