# -*- coding: utf-8 -*-

from odoo import fields, models, api


class TipoAdelanto(models.Model):
    _name = 'tipo.adelanto'
    _description = 'Tipo de Adelanto'

    name = fields.Char(string='Tipo de adelanto')
    code = fields.Char(string='Código')
    incluir_bono = fields.Boolean(string='Incluir bono destaque')
    por_bono = fields.Integer(
        string='Porcentaje bono destaque',
        default=100,
    )
    incluir_adelanto = fields.Boolean(string='Incluir adelantos')
    por_adelanto = fields.Integer(
        string='Porcentaje adelanto',
        default=100,
    )
    incluir_prestamo = fields.Boolean(string='Incluir prestamos')
    por_prestamo = fields.Integer(
        string='Porcentaje prestamo',
        default=100,
    )
    active = fields.Boolean(
        string='Activo',
        default=True,
    )
