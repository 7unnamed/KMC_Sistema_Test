# -*- coding: utf-8 -*-

from odoo import fields, models, api


class TipoAdelanto(models.Model):
    _name = 'tipo.adelanto'
    _description = 'Tipo de Adelanto'

    name = fields.Char(string='Tipo de adelanto')
    code = fields.Char(string='Código')
    active = fields.Boolean(
        string='Activo',
        default=True,
    )
