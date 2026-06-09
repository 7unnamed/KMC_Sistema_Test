# -*- coding: utf-8 -*-

import logging
from odoo import api, fields, models

# Configuramos el logger
_logger = logging.getLogger(__name__)

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    @api.depends('distribucion_move_ids')
    def _compute_distribucion_move_count(self):
        for record in self:
            record.distribucion_move_count = len(record.distribucion_move_ids)

    distribucion_move_ids = fields.Many2many(
        comodel_name='account.move',
        relation='account_payment_distribucion_move_rel',
        string='Distribución de movimientos',
    )
    distribucion_move_count = fields.Integer(
        string="# Distribuciones",
        compute="_compute_distribucion_move_count",
    )
    amount_utilizado = fields.Monetary(string='Utilizado')

    reconciled_move_ids = fields.Many2many(
        comodel_name='account.move',
        relation='account_payment_reconciled_move_rel',
        string='Asientos Reconciliados',
        readonly=True
    )


    def compute_amount_residual(self):
        for move_payment in self:
            amount_residual = move_payment.account_payable_or_receivable.amount_residual_currency
            move_payment.amount_residual = abs(amount_residual) - move_payment.amount_utilizado

    def button_open_distribuciones(self):
        action = {
            'name': "Distribuciones de pago",
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'context': {'create': False},
        }
        if len(self.reconciled_invoice_ids) == 1:
            action.update({
                'view_mode': 'form',
                'res_id': self.distribucion_move_ids.id,
            })
        else:
            action.update({
                'view_mode': 'list,form',
                'domain': [('id', 'in', self.distribucion_move_ids.ids)],
            })
        return action

    # def create(self, vals):
    #     """
    #     Sobrescribimos el método create para ejecutar la acción automáticamente
    #     después de crear un nuevo registro de cuenta de pago.
    #     """
    #     if not vals:
    #         raise ValueError("El diccionario 'vals' debe contener los valores necesarios para crear el registro.")
    #
    #     record = super(AccountPayment, self).create(vals)
    #
    #     record.action_get_reconciled_move_number()
    #
    #     return record

    def write(self, vals):
        partner_type = self._context.get('default_partner_type', False)
        if 'partner_type' in vals and partner_type:
            vals['partner_type'] = partner_type
        return super(AccountPayment, self).write(vals)

    def action_get_reconciled_move_number(self):
        """Accede a las líneas conciliadas de los asientos en distribucion_move_ids y obtiene el número del asiento reconciliado sin etiqueta 'Distribución de pago'"""
        _logger.info('Accediendo a los asientos conciliados de distribucion_move_ids...')

        for record in self:
            if not record.distribucion_move_ids:
                _logger.warning("No se encontraron distribuciones de movimientos (distribucion_move_ids).")
                continue

            reconciled_moves = []

            for move in record.distribucion_move_ids:
                _logger.debug(f'Accediendo al asiento de cuenta: {move.name}')

                for line in move.line_ids:
                    _logger.debug(f'Procesando línea de movimiento: {line.id}, Reconciliado: {line.reconciled}')

                    if line.reconciled:
                        _logger.info(f'La línea de movimiento {line.id} está conciliada.')

                        reconciliations = line.matched_debit_ids + line.matched_credit_ids
                        _logger.debug(f'Reconciliaciones encontradas: {len(reconciliations)}')

                        for reconcile in reconciliations:
                            _logger.debug(f'Procesando reconciliación: {reconcile.id}')

                            full_reconcile_id = reconcile.full_reconcile_id
                            if full_reconcile_id:
                                related_lines = self.env['account.move.line'].search([
                                    ('full_reconcile_id', '=', full_reconcile_id.id),
                                    ('id', '!=', line.id)  # Excluimos la línea actual
                                ])
                                _logger.debug(f'Líneas encontradas con el mismo full_reconcile_id: {related_lines.ids}')

                                for related_line in related_lines:
                                    if isinstance(related_line.name,
                                                  str) and 'Distribución de pago' not in related_line.name:
                                        _logger.info(
                                            f'Asiento conciliado encontrado sin etiqueta "Distribución de pago": {related_line.move_id.name}')

                                        reconciled_moves.append(related_line.move_id)
                                    else:
                                        _logger.debug(
                                            f'El asiento conciliado tiene la etiqueta "Distribución de pago": {related_line.move_id.name}')
                            else:
                                _logger.debug('La reconciliación no tiene un full_reconcile_id.')

            if reconciled_moves:
                record.reconciled_move_ids = [(6, 0, [move.id for move in reconciled_moves])]
            else:
                _logger.warning('No se encontraron asientos conciliados sin la etiqueta "Distribución de pago".')

        return False

    # def action_get_reconciled_move_number(self):
    #     """Accede a las líneas conciliadas de los asientos en distribucion_move_ids y obtiene el número del asiento reconciliado sin etiqueta 'Distribución de pago'"""
    #     _logger.info('Accediendo a los asientos conciliados de distribucion_move_ids...')
    #
    #     for record in self:
    #         if not record.distribucion_move_ids:
    #             _logger.warning("No se encontraron distribuciones de movimientos (distribucion_move_ids).")
    #             continue
    #
    #         reconciled_moves = []  # Lista para almacenar los movimientos reconciliados sin etiqueta "Distribución de pago"
    #
    #         for move in record.distribucion_move_ids:
    #             _logger.debug(f'Accediendo al asiento de cuenta: {move.name}')
    #
    #             # Accedemos a las líneas de contabilidad (move.line) del asiento
    #             for line in move.line_ids:
    #                 _logger.debug(f'Procesando línea de movimiento: {line.id}, Reconciliado: {line.reconciled}')
    #
    #                 # Verificamos si la línea está conciliada
    #                 if line.reconciled:
    #                     _logger.info(f'La línea de movimiento {line.id} está conciliada.')
    #
    #                     # Accedemos a las reconciliaciones de esta línea
    #                     reconciliations = line.matched_debit_ids + line.matched_credit_ids
    #                     _logger.debug(f'Reconciliaciones encontradas: {len(reconciliations)}')
    #
    #                     for reconcile in reconciliations:
    #                         # Verificamos si el nombre de la línea no contiene "Distribución de pago"
    #                         _logger.debug(f'Procesando reconciliación: {reconcile.id}')
    #
    #                         # Obtenemos el full_reconcile_id de la línea y buscamos las líneas con el mismo full_reconcile_id
    #                         full_reconcile_id = reconcile.full_reconcile_id
    #                         if full_reconcile_id:
    #                             # Buscar las líneas con el mismo full_reconcile_id
    #                             related_lines = self.env['account.move.line'].search([
    #                                 ('full_reconcile_id', '=', full_reconcile_id.id),
    #                                 ('id', '!=', line.id)  # Excluimos la línea actual
    #                             ])
    #                             # Log para ver las líneas encontradas
    #                             _logger.debug(f'Líneas encontradas con el mismo full_reconcile_id: {related_lines.ids}')
    #
    #                             # Verificamos que no tengan la etiqueta "Distribución de pago"
    #                             for related_line in related_lines:
    #                                 if 'Distribución de pago' not in related_line.name:
    #                                     _logger.info(
    #                                         f'Asiento conciliado encontrado sin etiqueta "Distribución de pago": {related_line.move_id.name}')
    #
    #                                     # Almacenamos el nombre del asiento en la lista
    #                                     reconciled_moves.append(related_line.move_id)
    #                                 else:
    #                                     _logger.debug(
    #                                         f'El asiento conciliado tiene la etiqueta "Distribución de pago": {related_line.move_id.name}')
    #                         else:
    #                             _logger.debug('La reconciliación no tiene un full_reconcile_id.')
    #
    #         # Actualizamos el campo Many2many con los asientos reconciliados encontrados
    #         if reconciled_moves:
    #             record.reconciled_move_ids = [(6, 0, [move.id for move in reconciled_moves])]
    #         else:
    #             _logger.warning('No se encontraron asientos conciliados sin la etiqueta "Distribución de pago".')
    #
    #     return False

    def action_update_all_reconciled_moves(self):
        """Actualizar todos los registros de account.payment con los asientos reconciliados sin etiqueta 'Distribución de pago'"""
        _logger.info('Actualizando todos los registros de account.payment...')

        all_payments = self.env['account.payment'].search([])  # Aquí buscamos todos los registros

        for payment in all_payments:
            try:
                payment.action_get_reconciled_move_number()
            except Exception as e:
                _logger.error(f'Error al actualizar el registro de pago {payment.id}: {str(e)}')

        _logger.info(f'Actualización completada para {len(all_payments)} registros de account.payment.')
        return True
