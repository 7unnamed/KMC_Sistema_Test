# -*- coding: utf-8 -*-

from odoo import api, models, fields


class WizardLineaCredito(models.TransientModel):
    _name = "wizard.linea.credito"

    fecha = fields.Datetime(string='Fecha')
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente',
    )
    linea_credito = fields.Float(string='Línea asignada')
    avance_linea = fields.Float(string='Avance línea')
    avance_por = fields.Float(string='% Avance')
