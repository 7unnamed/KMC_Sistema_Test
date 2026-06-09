import logging
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    mensaje_retencion = fields.Char(
        related='partner_id.mensaje_retencion',
        string='Mensaje Retención',
        readonly=True,
    )
    es_retencion = fields.Boolean(string='Tiene retención')

    nro_constancia_retencion = fields.Char(string="Número Constancia Retención")

    def crear_pago(self):
        result = super(AccountMove, self).crear_pago()

        payment_ids = self.env['account.payment'].search(result.get('domain', []))

        for record in self:
            if record.es_retencion:
                for payment in payment_ids:
                    payment.amount = record.amount_total * 0.97
        return result

    def crear_pago_retencion(self):
        """ Crea un solo pago de retención para todas las facturas seleccionadas y lo concilia correctamente """
        if not self.ids:
            raise UserError("Debe seleccionar al menos una factura.")

        partner_id = self[0].partner_id
        if any(move.partner_id != partner_id for move in self):
            raise UserError("Las facturas seleccionadas deben pertenecer al mismo proveedor.")

        if any(not move.es_retencion for move in self):
            raise UserError("Todas las facturas seleccionadas deben tener retención asignada.")

        total_retencion = round(sum(self.mapped(lambda r: r.amount_total * 0.03)), 2)

        cuentas_facturas = self.mapped('line_ids').filtered(lambda l: l.account_id.internal_type == 'payable').mapped(
            'account_id')

        if not cuentas_facturas:
            raise UserError("No se encontró una cuenta por pagar en las facturas seleccionadas.")

        if len(cuentas_facturas) > 1:
            raise UserError(
                "Las facturas seleccionadas tienen diferentes cuentas contables. No se pueden conciliar en un solo pago.")

        cuenta_factura = cuentas_facturas[0]

        payment_vals = {
            'payment_type': 'outbound',
            'partner_type': 'supplier',
            'partner_id': partner_id.id,
            'amount': total_retencion,
            'currency_id': self[0].currency_id.id,
            'destination_account_id': cuenta_factura.id,  #
        }

        payment = self.env['account.payment'].create(payment_vals)
        payment.action_post()  # Confirmar el pago

        payment.reconciled_bill_ids |= self

        self._conciliar_pago_retencion(payment)

        return {
            'name': 'Pago de Retención',
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'view_mode': 'form',
            'res_id': payment.id,
        }

    def _conciliar_pago_retencion(self, payment):
        """ Conciliar el pago de retención con cada factura asignándole solo su 3% """
        facturas_conciliadas = []

        for factura in self:
            monto_retencion = round(factura.amount_total * 0.03, 2)

            factura_lines = factura.line_ids.filtered(
                lambda l: l.account_id.internal_type == 'payable' and not l.reconciled
            )

            payment_lines = payment.move_id.line_ids.filtered(
                lambda l: l.account_id.internal_type == 'payable' and not l.reconciled
            )

            if not payment_lines or not factura_lines:
                _logger.warning(
                    f"No hay líneas disponibles para conciliar en la factura {factura.name} o en el pago {payment.name}.")
                continue

            payment_line = payment_lines.filtered(lambda l: abs(l.balance) >= monto_retencion)
            factura_line = factura_lines.filtered(lambda l: abs(l.balance) >= monto_retencion)

            if not payment_line or not factura_line:
                _logger.warning(
                    f"No se encontraron líneas adecuadas para conciliar la factura {factura.name} con el pago {payment.name}.")
                continue

            try:
                _logger.info(f"Conciliando factura {factura.name} con el pago {payment.name} por {monto_retencion}.")
                matched_move = self.env['account.partial.reconcile'].create({
                    'debit_move_id': factura_line[0].id,
                    'credit_move_id': payment_line[0].id,
                    'amount': monto_retencion,
                    'debit_amount_currency': monto_retencion,
                    'credit_amount_currency': monto_retencion
                })

                if matched_move:
                    facturas_conciliadas.append(factura.id)
                    _logger.info(f"Conciliación exitosa para la factura {factura.name} con el pago {payment.name}.")
                else:
                    _logger.error(f"Error conciliando la factura {factura.name} con el pago {payment.name}.")
            except Exception as e:
                _logger.error(f"Error conciliando la factura {factura.name} con el pago {payment.name}: {e}")
                raise UserError(
                    f"Error conciliando la factura {factura.name} con el pago {payment.name}. Verifica que no estén ya conciliados.")

        if facturas_conciliadas:
            _logger.info(f"Facturas conciliadas con el pago {payment.id}: {facturas_conciliadas}")
            payment.reconciled_bill_ids |= self.browse(facturas_conciliadas)

        if facturas_conciliadas:
            self.browse(facturas_conciliadas).write({'nro_constancia_retencion': payment.retencion_correlativo})
            _logger.info(
                f"Número de retención {payment.retencion_correlativo} actualizado para facturas: {facturas_conciliadas}")