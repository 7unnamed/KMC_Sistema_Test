# -*- coding: utf-8 -*-

from odoo import fields, models


class Empaque(models.Model):
    _name = "empaque"

    name = fields.Char(string='Nombre')
    active = fields.Boolean(string='Activo', default=True)
