import logging
from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class AccountPayment(models.Model):
    _inherit = "account.payment"

    retencion_correlativo = fields.Char(string="Número Retención")

    def write(self, vals):
        """Cuando se actualiza el pago, propagar el número de retención a las facturas relacionadas"""
        result = super(AccountPayment, self).write(vals)

        if 'retencion_correlativo' in vals:
            for payment in self:
                if payment.retencion_correlativo:
                    _logger.info(f"Actualizando facturas con el número de retención: {payment.retencion_correlativo}")

                    if not payment.reconciled_bill_ids:
                        _logger.warning(
                            f"El pago {payment.id} aún no tiene facturas conciliadas. Se intentará nuevamente.")
                        continue

                    moves = payment.reconciled_bill_ids.filtered(lambda m: m.es_retencion)

                    if not moves:
                        _logger.warning(f"No se encontraron facturas con retención relacionadas al pago {payment.id}.")
                        continue

                    _logger.info(f"Se encontraron {len(moves)} facturas relacionadas al pago {payment.id}.")

                    moves.write({'nro_constancia_retencion': payment.retencion_correlativo})

                    _logger.info(f"Número de constancia de retención actualizado en todas las facturas.")

        return result
