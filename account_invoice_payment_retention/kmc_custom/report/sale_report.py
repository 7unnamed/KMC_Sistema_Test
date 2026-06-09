# -*- coding: utf-8 -*-

from odoo import api, fields, models


class SaleReport(models.Model):
    _inherit = "sale.report"

    usuario_responsable = fields.Many2one(
        comodel_name='res.users',
        string='Usuario responsable',
    )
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
    invoice_status = fields.Selection(
        selection=[
            ('upselling', 'Upselling Opportunity'),
            ('invoiced', 'Fully Invoiced'),
            ('to invoice', 'To Invoice'),
            ('no', 'Nothing to Invoice'),
        ],
        string='Estado factura',
    )

    def _query(self, with_clause='', fields={}, groupby='', from_clause=''):
        fields['invoice_status'] = ", s.invoice_status"
        fields['usuario_responsable'] = ", s.usuario_responsable"
        fields['familia_id'] = ", t.familia_id"
        fields['sub_familia_id'] = ", t.sub_familia_id"
        fields['marca_id'] = ", t.marca_id"
        groupby += ', s.invoice_status, s.usuario_responsable, t.familia_id, t.sub_familia_id, t.marca_id'
        return super(SaleReport, self)._query(with_clause, fields, groupby, from_clause)
