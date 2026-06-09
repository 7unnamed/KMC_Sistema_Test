# -*- coding: utf-8 -*-

from odoo import models, fields


class ResUsers(models.Model):
    _inherit = 'res.users'

    property_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string='Diario predeterminado',
        company_dependent=True,
        check_company=True,
    )
    property_picking_sequence_id = fields.Many2one(
        comodel_name='ir.sequence',
        string='Secuencia predeterminada',
        company_dependent=True,
        check_company=True,
    )
    es_vendedor = fields.Boolean(
        string='Es vendedor',
    )
