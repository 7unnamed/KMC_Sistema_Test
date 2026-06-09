# -*- coding: utf-8 -*-

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    activar_riqra = fields.Boolean(
        string='Activar Riqra',
    )
    riqra_url = fields.Char(
        string='URL',
    )
    riqra_key = fields.Char(
        string='API key',
    )
