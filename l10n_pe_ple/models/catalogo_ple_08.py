# -*- coding: utf-8 -*-

from odoo import api, fields, models


class CatalogoPle08(models.Model):
    _name = "catalogo.ple.08"

    name = fields.Char(string='Nombre')
    code = fields.Char(string='Codigo')

