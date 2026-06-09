# -*- coding: utf-8 -*-

from odoo import fields, models, api


class AccountInvoiceReport(models.Model):
    _inherit = "account.invoice.report"

    familia_id = fields.Many2one(
        comodel_name='familia',
        string='Familia',
    )
    sub_familia_id = fields.Many2one(
        comodel_name='sub.familia',
        string='Sub Familia',
    )
    marca_id = fields.Many2one(
        comodel_name='marca',
        string='Marca',
    )
    usuario_responsable = fields.Many2one(
        comodel_name='res.users',
        string='Usuario responsable',
    )

    def _select(self):
        res = super(AccountInvoiceReport, self)._select()
        res += ",move.usuario_responsable , template.familia_id, template.sub_familia_id, template.marca_id"
        return res
