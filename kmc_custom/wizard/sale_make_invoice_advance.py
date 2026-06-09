# -*- coding: utf-8 -*-

from odoo import api, fields, models


class SaleAdvancePaymentInv(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'

    def _prepare_invoice_values(self, order, name, amount, so_line):
        res = super(SaleAdvancePaymentInv, self)._prepare_invoice_values(order, name, amount, so_line)
        res['l10n_pe_edi_service_order'] = order.nro_oc
        return res

    def create_invoices(self):
        res = super(SaleAdvancePaymentInv, self).create_invoices()
        sale_ids = self.env['sale.order'].browse(self._context.get('active_ids', []))
        for sale_id in sale_ids:
            picking_ids = sale_id.picking_ids.filtered(
                lambda o: o.l10n_pe_edi_picking_name
            )
            for picking_id in picking_ids:
                invoice_ids = sale_id.invoice_ids.filtered(
                    lambda o: not o.l10n_pe_edi_picking_number_ids
                )
                for invoice_id in invoice_ids:
                    self.env['l10n_pe_edi.picking.number'].create({
                        'invoice_id': invoice_id.id,
                        'name': picking_id.l10n_pe_edi_picking_name,
                        'partner_id': invoice_id.partner_id.id,
                        'type': '1',
                    })
        return res
