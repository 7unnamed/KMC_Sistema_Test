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

    proveedor_id = fields.Many2one(
        comodel_name='res.partner',
        string='Proveedor',
        store=True,
    )

    categoria_cliente = fields.Char(string='Categoria de cliente')
    unidad_negocio = fields.Char(string='Unidad Negocio')

    def _select(self):
        res = super(AccountInvoiceReport, self)._select()
        res += """
            , move.usuario_responsable
            , template.familia_id
            , template.sub_familia_id
            , template.marca_id
            , line.proveedor_id

            , (
                SELECT string_agg(pc.name, ', ')
                FROM res_partner_res_partner_category_rel rel
                JOIN res_partner_category pc ON pc.id = rel.category_id
                WHERE rel.partner_id = move.partner_id
            ) as categoria_cliente

            , partner.unidad_negocio as unidad_negocio
        """
        return res

    #
    #
    # def _select(self):
    #     res = super(AccountInvoiceReport, self)._select()
    #     res += ",move.usuario_responsable , template.familia_id, template.sub_familia_id, template.marca_id,move.partner_id"
    #     return res
