# -*- coding: utf-8 -*-

from odoo import api, models, fields


class WizardCRMIndicador(models.TransientModel):
    _name = "wizard.crm.indicador"

    tot_oportunidad = fields.Integer(
        string='Total oportunidades',
    )
    oport_cot = fields.Integer(
        string='Oportunidades con cotización',
    )
    oport_cot_por = fields.Float(
        string='Oportunidades con cotización (%)',
    )
    oport_ped = fields.Integer(
        string='Oportunidades con pedido',
    )
    oport_ped_por = fields.Float(
        string='Oportunidades con pedido (%)',
    )
