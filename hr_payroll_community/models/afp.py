# -*- coding: utf-8 -*-

from odoo import api, models, fields


class Afp(models.Model):
    _name = "afp"

    name = fields.Char(string='AFP')
    active = fields.Boolean(
        string='Activo',
        default=True,
    )
