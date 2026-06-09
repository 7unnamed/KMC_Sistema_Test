# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

import logging

_logger = logging.getLogger(__name__)


class CompensacionFacturaWizard(models.TransientModel):
    _name = 'compensacion.factura.wizard'
    _description = 'Wizard para compensación de facturas cliente vs proveedor'

    partner_id = fields.Many2one(
        'res.partner',
        string='Cliente',
        required=True,
        readonly=True
    )
    factura_cliente_id = fields.Many2one(
        'account.move',
        string='Factura de Cliente',
        domain="[('partner_id', '=', partner_id), ('move_type', '=', 'out_invoice'), ('payment_state', '!=', 'paid')]",
        required=True
    )
    facturas_proveedor_ids = fields.Many2many(
        'account.move',
        string='Facturas de Proveedor a Compensar',
        domain="[('partner_id', '=', partner_id), ('move_type', '=', 'in_invoice'), ('payment_state', '!=', 'paid')]"
    )
    monto_total_compensar = fields.Monetary(
        string='Total a Compensar',
        compute='_compute_monto_total_compensar',
        store=False
    )
    monto_total_cobrar = fields.Monetary(
        string='Total a Compensar',
        compute='_compute_monto_total_cobrar',
        store=False
    )
    currency_id = fields.Many2one(related='factura_cliente_id.currency_id', store=True)

    # @api.onchange('facturas_proveedor_ids')
    # def _onchange_facturas_proveedor_ids(self):
    #     for rec in self:
    #         print('total a compensar')
    #         rec.monto_total_compensar = sum(line.amount_residual for line in rec.facturas_proveedor_ids)
    #         print(rec.monto_total_compensar)

    @api.depends('factura_cliente_id')
    def _compute_monto_total_cobrar(self):
        for wizard in self:
            total = 0.0
            _logger.info("[COMPENSACIÓN factura cliente] Recalculando monto total a compensar")
            for factura in wizard.factura_cliente_id:
                _logger.info("[COMPENSACIÓN] Factura cliente: %s (ID: %s, State: %s, Residual: %s, Total: %s)", factura.name,
                             factura.id, factura.state, factura.amount_residual, factura.amount_total)
                if factura.id and factura._origin:
                    if factura.state in ('posted', 'open'):
                        total += factura.amount_residual
                else:
                    total += factura.amount_total
            wizard.monto_total_cobrar = total
            _logger.info("[COMPENSACIÓN factura cliente] Total calculado: %s", total)

    @api.depends('facturas_proveedor_ids')
    def _compute_monto_total_compensar(self):
        for wizard in self:
            total = 0.0
            _logger.info("[COMPENSACIÓN] Recalculando monto total a compensar")
            for factura in wizard.facturas_proveedor_ids:
                _logger.info("[COMPENSACIÓN] Factura: %s (ID: %s, State: %s, Residual: %s, Total: %s)", factura.name,
                             factura.id, factura.state, factura.amount_residual, factura.amount_total)
                if factura.id and factura._origin:
                    if factura.state in ('posted', 'open'):
                        total += factura.amount_residual
                else:
                    total += factura.amount_total
            wizard.monto_total_compensar = total
            _logger.info("[COMPENSACIÓN] Total calculado: %s", total)

    def action_aplicar_compensacion(self):
        self.ensure_one()

        if not self.facturas_proveedor_ids:
            raise UserError("Debes seleccionar al menos una factura de proveedor para compensar.")

        if not self.factura_cliente_id:
            raise UserError("Debes seleccionar una factura de cliente para compensar.")

        if self.monto_total_compensar > self.monto_total_cobrar:
            raise UserError("El monto a compensar no puede exceder el monto pendiente de la factura de cliente.")

        # Buscar diario de compensación
        journal = self.env['account.journal'].search([
            ('type', 'in', ['general', 'cash']),
            ('name', 'ilike', 'COMPENSA')
        ], limit=1)
        if not journal:
            raise UserError('No se encontró un diario llamado COMPENSACIONES.')

        # Método de pago
        payment_method = self.env['account.payment.method'].search([
            ('payment_type', '=', 'outbound')
        ], limit=1)
        if not payment_method:
            raise UserError('No se encontró un método de pago saliente para usar en compensaciones.')

        pagos_creados = []

        for factura_proveedor in self.facturas_proveedor_ids:
            monto = factura_proveedor.amount_residual

            pago_proveedor = self.env['account.payment'].create({
                'payment_type': 'outbound',
                'partner_type': 'supplier',
                'partner_id': self.partner_id.id,
                'amount': monto,
                'currency_id': factura_proveedor.currency_id.id,
                'date': fields.Date.context_today(self),
                'journal_id': journal.id,
                'payment_method_id': payment_method.id,
                'ref': f"Compensación con factura cliente {self.factura_cliente_id.name}",
                # 'invoice_ids': [(6, 0, [factura_proveedor.id])],
            })
            pago_proveedor.action_post()
            pago_proveedor.sudo().reconcile_invoice(factura_proveedor)
            pagos_creados.append(pago_proveedor)

        total_compensado = sum(p.amount for p in pagos_creados)
        payment_method_in = self.env['account.payment.method'].search([
            ('payment_type', '=', 'inbound')
        ], limit=1)
        if not payment_method_in:
            raise UserError('No se encontró un método de pago entrante para usar en compensaciones.')

        pago_cliente = self.env['account.payment'].create({
            'payment_type': 'inbound',
            'partner_type': 'customer',
            'partner_id': self.partner_id.id,
            'amount': total_compensado,
            'currency_id': self.factura_cliente_id.currency_id.id,
            'date': fields.Date.context_today(self),
            'journal_id': journal.id,
            'payment_method_id': payment_method_in.id,
            'ref': f"Compensación desde facturas proveedor: {', '.join(self.facturas_proveedor_ids.mapped('name'))}",
            # 'invoice_ids': [(6, 0, [self.factura_cliente_id.id])],
        })
        pago_cliente.action_post()
        pago_cliente.sudo().reconcile_invoice(self.factura_cliente_id)

        return {'type': 'ir.actions.act_window_close'}

    # def action_aplicar_compensacion(self):
    #     journal = self.env['account.journal'].search([('type', 'in', ['general','cash']), ('name', 'ilike', 'COMPENSA')], limit=1)
    #     if not journal:
    #         raise UserError('No se encontró un diario llamado COMPENSACIONES')
    #
    #     payment_method = self.env['account.payment.method'].search([('payment_type', '=', 'outbound')], limit=1)
    #     if not payment_method:
    #         raise UserError('No se encontró un método de pago saliente configurado para usar en compensaciones.')
    #
    #     pagos_creados = []
    #
    #     for factura_proveedor in self.facturas_proveedor_ids:
    #         monto = factura_proveedor.amount_residual
    #
    #         pago = self.env['account.payment'].create({
    #             'payment_type': 'outbound',
    #             'partner_type': 'supplier',
    #             'partner_id': self.partner_id.id,
    #             'amount': monto,
    #             'currency_id': factura_proveedor.currency_id.id,
    #             'date': fields.Date.context_today(self),
    #             'journal_id': journal.id,
    #             'payment_method_id': payment_method.id,
    #             'ref': f"Compensación con factura {self.factura_cliente_id.name}",
    #             'invoice_ids': [(6, 0, [factura_proveedor.id])],
    #         })
    #         pago.action_post()
    #         pago.sudo().reconcile_invoice(factura_proveedor)
    #         pagos_creados.append(pago)
    #
    #     for pago in pagos_creados:
    #         pago_copy = pago.copy({
    #             'payment_type': 'inbound',
    #             'partner_type': 'customer',
    #             'ref': f"Aplicado desde compensación de {pago.ref}"
    #         })
    #         pago_copy.action_post()
    #         pago_copy.sudo().reconcile_invoice(self.factura_cliente_id)
    #
    #     return {'type': 'ir.actions.act_window_close'}


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def reconcile_invoice(self, factura):
        self.ensure_one()
        lines_pago = self.move_id.line_ids.filtered(
            lambda l: l.account_id.reconcile and not l.reconciled and l.partner_id == self.partner_id)
        lines_factura = factura.line_ids.filtered(
            lambda l: l.account_id.reconcile and not l.reconciled and l.partner_id == self.partner_id)

        (lines_pago + lines_factura).reconcile()
        return True