# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    activar_riqra = fields.Boolean(
        string='Activar Riqra',
        related='company_id.activar_riqra',
        readonly=False,
    )
    riqra_url = fields.Char(
        string='URL',
        related='company_id.riqra_url',
        readonly=False,
    )
    riqra_key = fields.Char(
        string='API key',
        related='company_id.riqra_key',
        readonly=False,
    )
