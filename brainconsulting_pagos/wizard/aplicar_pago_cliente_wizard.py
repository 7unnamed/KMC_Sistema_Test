# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError


class AplicarPagoCliente(models.TransientModel):
    _name = 'aplicar.pago.cliente.wizard'

    fch_inicio = fields.Date(string='Fecha inicial')
    fch_fin = fields.Date(string='Fecha final')
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Proveedor',
    )
    aplicar_pago_line_ids = fields.One2many(
        comodel_name='aplicar.pago.cliente.line.wizard',
        inverse_name='aplicar_pago_id',
        string='Pagos',
    )
    destination_account_ids = fields.Many2many(
        comodel_name='account.account',
        string='Cuenta origen',
    )

    @api.onchange('partner_id', 'fch_inicio', 'fch_fin', 'destination_account_ids')
    def _onchange_pagos(self):
        self.aplicar_pago_line_ids = False
        if self.partner_id and self.fch_inicio and self.fch_fin:
            domain = [
                ('date', '>=', self.fch_inicio),
                ('date', '<=', self.fch_fin),
                ('partner_id', '=', self.partner_id.id),
                ('payment_type', '=', 'inbound'),
                ('is_internal_transfer', '=', False),
                # ('estado_pago', 'not in', ['conciliado', 'conciliad_bn', 'cancelado']),
                ('state', '=', 'posted'),
            ]
            if self.destination_account_ids:
                domain.append(('destination_account_id', 'in', self.destination_account_ids.ids))
            pagos = self.env['account.payment'].search(domain).filtered(lambda x: x.amount_residual > 0)
            lines = []
            for pago in pagos:
                lines.append((0, 0, {
                    'payment_id': pago.id,
                }))
            self.aplicar_pago_line_ids = lines

    def aplicar_pagos(self):
        self.revisar_pagos()
        for line in self.aplicar_pago_line_ids.filtered(lambda x: x.move_ids):
            for move in line.move_ids:
                line_ids = [
                    (0, 0, {
                        'account_id': line.destination_account_id.id,
                        'partner_id': self.partner_id.id,
                        'name': 'Distribución de pago {0}'.format(line.payment_id.name),
                        'amount_currency': move.importe + move.redondeo,
                        'currency_id': move.currency_id.id,
                        'debit': move.importe + move.redondeo,
                        'credit': 0,
                    }),
                    (0, 0, {
                        'account_id': line.final_account_id.id,
                        'partner_id': self.partner_id.id,
                        'name': 'Distribución de pago {0}'.format(line.payment_id.name),
                        'amount_currency': move.importe,
                        'currency_id': move.currency_id.id,
                        'debit': 0,
                        'credit': move.importe,
                    }),
                ]
                if move.redondeo:
                    line_ids.append((0, 0, {
                        'account_id': move.cuenta_redondeo_id.id,
                        'partner_id': self.partner_id.id,
                        'name': 'Difrencia por redondeo',
                        'amount_currency': move.redondeo,
                        'currency_id': move.currency_id.id,
                        'debit': 0,
                        'credit': move.redondeo,
                    }))
                data = {
                    'date': fields.Date.today(),
                    'move_type': 'entry',
                    'journal_id': line.payment_id.journal_id.id,
                    'line_ids': line_ids,
                }
                new_move_id = self.env['account.move'].create(data)
                new_move_id.action_post()
                line.payment_id.distribucion_move_ids = [(4, new_move_id.id)]
                new_move_line_id = new_move_id.line_ids.filtered(lambda x: x.credit and x.account_id == line.final_account_id)
                invoice_move_line_id = move.move_id.line_ids.filtered(lambda x: x.account_id == line.final_account_id)
                if new_move_line_id and invoice_move_line_id:
                    conciliacion_data = {
                        'id': None,
                        'mv_line_ids': [new_move_line_id.id, invoice_move_line_id.id],
                        'new_mv_line_dicts': [],
                        'type': None,
                    }
                    self.env['account.reconciliation.widget'].process_move_lines([conciliacion_data])
                    # Asociar la factura al pago, en reconciled_invoice_ids
                    if move.move_id.move_type in ['out_invoice', 'in_invoice', 'out_refund', 'in_refund']:
                        # Añadir la factura a las facturas reconciliadas del pago
                        line.payment_id.reconciled_invoice_ids |= move.move_id

    def revisar_pagos(self):
        for line in self.aplicar_pago_line_ids:
            if line.amount_a_pagar > 0:
                if line.amount_a_pagar > line.amount_residual:
                    raise UserError('El monto a pagar es mayor al monto restante del pago {0}'.format(line.payment_id.name))
                for move_id in line.move_ids:
                    if move_id.importe > move_id.amount_residual:
                        raise UserError('El monto a pagar es mayor al monto restante de la liquidación {0}'.format(move_id.move_id.name))
                line.payment_id.amount_utilizado += line.amount_a_pagar


class AplicarPagoClienteLine(models.TransientModel):
    _name = 'aplicar.pago.cliente.line.wizard'

    aplicar_pago_id = fields.Many2one(
        comodel_name='aplicar.pago.cliente.wizard',
        string='Aplicar pago',
    )
    payment_id = fields.Many2one(
        comodel_name='account.payment',
        string='Pago',
    )
    date = fields.Date(
        string='Fecha',
        related='payment_id.date',
    )
    ref = fields.Char(
        string='Referencia',
        related='payment_id.ref',
    )
    destination_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta origen',
        related='payment_id.destination_account_id',
    )
    final_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta destino',
    )
    amount = fields.Monetary(
        string='Debe',
        related='payment_id.amount',
    )
    amount_residual = fields.Monetary(
        string='Haber',
        related='payment_id.amount_residual',
    )
    amount_a_pagar = fields.Monetary(string='A pagar')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        related='payment_id.currency_id',
    )
    move_ids = fields.One2many(
        comodel_name='aplicar.pago.cliente.line.invoice.wizard',
        inverse_name='aplicar_pago_line_id',
        string='Liquidaciones',
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Proveedor',
        related='aplicar_pago_id.partner_id',
    )

    @api.onchange('move_ids')
    def _onchange_move_ids(self):
        self.amount_a_pagar = sum(self.move_ids.mapped('importe'))
        pago_move_ids = self.move_ids.filtered(lambda x: x.move_id)
        if pago_move_ids:
            pago_move_id = pago_move_ids[0]
            move_line_ids = pago_move_id.move_id.line_ids.filtered(lambda x: x.date_maturity)
            if move_line_ids:
                move_line_id = move_line_ids[0]
                self.final_account_id = move_line_id.account_id.id


class AplicarPagoClienteLineInvoice(models.TransientModel):
    _name = 'aplicar.pago.cliente.line.invoice.wizard'

    def _get_cuentas_redondeo(self):
        company_id = self.env.user.company_id
        return [
            ('id', 'in', [
                company_id.ajuste_por_redondeo.id,
                company_id.redondeo.id,
            ]),
        ]

    aplicar_pago_line_id = fields.Many2one(
        comodel_name='aplicar.pago.cliente.line.wizard',
        string='Aplicar linea de pago',
    )
    move_id = fields.Many2one(
        comodel_name='account.move',
        string='Factura',
    )
    amount_total = fields.Monetary(
        string='Debe',
        related='move_id.amount_total',
    )
    amount_residual = fields.Monetary(
        string='Haber',
        related='move_id.amount_residual',
    )
    importe = fields.Monetary(string='A pagar')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        related='move_id.currency_id',
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Proveedor',
    )
    redondeo = fields.Monetary(
        string='Redondeo',
    )
    cuenta_redondeo_id = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta redondeo',
        domain=_get_cuentas_redondeo,
    )
