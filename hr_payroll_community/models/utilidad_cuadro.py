# -*- coding: utf-8 -*-

from odoo import fields, models, api


class UtilidadCuadro(models.Model):
    _name = 'utilidad.cuadro'
    _description = 'Cuadro de utilidades'

    def _default_ano(self):
        ano_actual = fields.Datetime.now().year
        ano_id = self.env['ano'].search([
            ('name', '=', str(ano_actual))
        ])
        if not ano_id:
            for x in range(-1, 2):
                ano = str(ano_actual + x)
                nuevo_ano_id = self.env['ano'].search([
                    ('name', '=', ano)
                ])
                if not nuevo_ano_id:
                    nuevo_ano_id = self.env['ano'].create({
                        'name': ano,
                    })
                    if not ano_id and ano_actual == int(ano):
                        ano_id = nuevo_ano_id
        return ano_id

    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )
    base = fields.Float(string='Base')
    tasa = fields.Float(
        string='Tasa (%)',
        default=8,
    )
    fch_emision = fields.Date(
        string='Fecha de Emisión',
        default=fields.Date.today,
    )
