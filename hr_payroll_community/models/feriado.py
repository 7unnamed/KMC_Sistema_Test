# -*- coding: utf-8 -*-

from odoo import api, models, fields
from odoo.tools.misc import format_date


class Feriado(models.Model):
    _name = "feriado"

    name = fields.Char(string='Feriado')
    fecha = fields.Date(string='Fecha')
    descripcion = fields.Char(string='Nombre')
    tipo = fields.Selection([
        ('descanso', 'Descanso'),
        ('feriado', 'Feriado'),
    ], string='Tipo')
    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
    )

    @api.onchange('fecha', 'descripcion')
    def _onchange_name(self):
        if self.fecha and self.descripcion:
            self.name = '[{0}] {1}'.format(
                format_date(self.env, fields.Date.to_string(self.fecha)),
                self.descripcion,
            )
            self.obtener_ano()
        elif self.fecha:
            self.name = '[{0}]'.format(
                format_date(self.env, fields.Date.to_string(self.fecha)),
            )
            self.obtener_ano()
        else:
            self.name = '/'

    def obtener_ano(self):
        ano_seleccionado = self.fecha.year
        ano_id = self.env['ano'].search([
            ('name', '=', str(ano_seleccionado))
        ])
        if not ano_id:
            for x in range(-1, 2):
                ano = str(ano_seleccionado + x)
                nuevo_ano_id = self.env['ano'].search([
                    ('name', '=', ano)
                ])
                if not nuevo_ano_id:
                    nuevo_ano_id = self.env['ano'].create({
                        'name': ano,
                    })
                    if not ano_id and ano_seleccionado == int(ano):
                        ano_id = nuevo_ano_id
        self.ano_id = ano_id
