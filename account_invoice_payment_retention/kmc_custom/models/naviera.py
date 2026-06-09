# -*- coding: utf-8 -*-

from odoo import fields, models


class Naviera(models.Model):
    _name = "naviera"

    name = fields.Char(string='Nombre')
    active = fields.Boolean(string='Activo', default=True)
