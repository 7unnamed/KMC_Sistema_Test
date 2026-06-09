# -*- coding: utf-8 -*-

from odoo import fields, models


class ResumenImportarAsistencia(models.TransientModel):
    _name = "resumen.importar.asistencia"
    _order = 'tipo'

    tipo = fields.Selection(selection=[
        ('error', 'Error'),
        ('warning', 'Advertencia'),
    ], string='Tipo')
    name = fields.Char(string='Descripción')
    importar_asistencia_id = fields.Many2one(
        comodel_name='importar.asistencia',
        string='Importar asistencia',
    )
