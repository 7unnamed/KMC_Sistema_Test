# -*- coding: utf-8 -*-

from odoo import models, fields, api


class OtroDescuento(models.Model):
    _name = 'otro.descuento'

    name = fields.Char(string='Motivo')
    active = fields.Boolean(
        string='Activo',
        default=True,
    )
