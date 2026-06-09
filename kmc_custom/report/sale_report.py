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
    proveedor_id = fields.Many2one(
        comodel_name='res.partner',
        string='Proveedor',
        store=True,
    )

    categoria_cliente = fields.Char(string='Categoria de cliente')
    unidad_negocio = fields.Char(string='Unidad Negocio')

    def _query(self, with_clause='', fields={}, groupby='', from_clause=''):
        fields['invoice_status'] = ", s.invoice_status"
        fields['usuario_responsable'] = ", s.usuario_responsable"
        fields['familia_id'] = ", t.familia_id"
        fields['sub_familia_id'] = ", t.sub_familia_id"
        fields['marca_id'] = ", t.marca_id"
        fields['proveedor_id'] = ", l.proveedor_id"
        fields['categoria_cliente'] = """
            , (
                SELECT string_agg(pc.name, ', ')
                FROM res_partner_res_partner_category_rel rel
                JOIN res_partner_category pc ON pc.id = rel.category_id
                WHERE rel.partner_id = s.partner_id
            ) as categoria_cliente
        """
        fields['unidad_negocio'] = ", partner.unidad_negocio"
        groupby += ', s.invoice_status, s.usuario_responsable, t.familia_id, t.sub_familia_id, t.marca_id,l.proveedor_id,partner.unidad_negocio'
        return super(SaleReport, self)._query(with_clause, fields, groupby, from_clause)