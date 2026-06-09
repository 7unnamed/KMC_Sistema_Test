# -*- coding: utf-8 -*-

from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    def crear_pago(self):
        pagos = []
        for record in self:
            purchase_id = record.env['purchase.order'].search([
                ('name', '=', record.invoice_origin)
            ])
            payment_id = record.env['account.payment'].create({
                'payment_type': 'outbound',
                'partner_type': 'supplier',
                'partner_id': record.partner_id.id,
                'amount': record.amount_total,
                'currency_id': record.currency_id.id,
                'nro_orden_compra': purchase_id.id if purchase_id else False,
                'nro_liquidacion': record.id,
            })
            payment_id._onchange_nro_orden_compra()
            payment_id._onchange_nro_liquidacion()
            payment_id._llena_descripcion()
            payment_id._trae_total()
            pagos.append(payment_id.id)
        return {
            'name': 'Pagos',
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', pagos)],
        }
