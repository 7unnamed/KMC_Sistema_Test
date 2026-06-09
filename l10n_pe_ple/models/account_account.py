# -*- coding: utf-8 -*-

from odoo import api, fields, models


class AccountAccount(models.Model):
    _inherit = 'account.account'

    catalogo_ple_08_id = fields.Many2one(
        comodel_name='catalogo.ple.08',
        string='Catálogo 08',
    )
    balance_comprobacion = fields.Selection(selection=[
        ('transferencia', 'Transferencia por naturaleza'),
        ('inventario', 'Inventarios'),
        ('resultado', 'Resultados'),
    ], string='Balance de comprobación', default='inventario')
