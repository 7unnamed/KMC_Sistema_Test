# -*- coding: utf-8 -*-

from odoo import fields, models


class ResCompany(models.Model):
    _name = 'res.company'
    _inherit = ['res.company', 'image.mixin']

    representante_id = fields.Many2one(
        comodel_name='res.partner',
        string='Representante legal',
    )
    rem_variable_id = fields.Many2one(
        comodel_name='hr.salary.rule',
        string='Regla salarial',
    )
    partida_electronica = fields.Char(
        string='Partida electrónica',
    )

