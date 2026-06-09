# -*- coding: utf-8 -*-

from odoo import models, fields


class SalaryRule(models.Model):
    _inherit = 'hr.salary.rule'

    renta_quinta_categoria = fields.Boolean(
        string='Renta de Quinta Categoría',
        default=True,
    )
    proyecta = fields.Boolean(
        string='¿Se proyecta?',
        default=True,
    )
