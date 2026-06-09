# -*- coding: utf-8 -*-

from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    mosel_es_aprobador = fields.Boolean(
        string='¿Es aprobador?'
    )
