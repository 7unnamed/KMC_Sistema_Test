# -*- coding: utf-8 -*-

from odoo import fields, models


class Octogono(models.Model):
    _name = "octogono"

    name = fields.Char(string='Nombre')
    active = fields.Boolean(string='Activo', default=True)
