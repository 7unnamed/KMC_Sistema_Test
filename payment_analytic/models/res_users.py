# -*- coding: utf-8 -*-

from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    aprobador_por_defecto = fields.Boolean(
        string='Aprobador por defecto'
    )
