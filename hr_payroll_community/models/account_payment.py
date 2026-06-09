# -*- coding: utf-8 -*-

from odoo import api, models, fields
from odoo.exceptions import UserError


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    payslip_id = fields.Many2one(
        comodel_name='hr.payslip',
        string='Payslip'
    )

    # def button_payment_post_second(self):
    #     res = super(AccountPayment, self).button_payment_post_second()
    #     for record in self:
    #         if record.payslip_id:
    #             salary_rule_ids = record.payslip_id.line_ids.salary_rule_id
    #             distribucion_rule_ids = salary_rule_ids.filtered(lambda x: x.distribucion_pago)
    #             if distribucion_rule_ids:
    #                 distribucion_total = sum(record.payslip_id.line_ids.filtered(lambda x: x.salary_rule_id.id in distribucion_rule_ids.ids).mapped('total'))
    #                 data = {
    #                     'date': fields.Date.today(),
    #                     'move_type': 'entry',
    #                     'journal_id': record.journal_id.id,
    #                     'line_ids': [
    #                         (0, 0, {
    #                             'account_id': record.payslip_id.employee_id.department_id.account_id.id,
    #                             'partner_id': record.partner_id.id,
    #                             'name': 'Distribución de pago {0}'.format(record.payment_id.name),
    #                             'amount_currency': -distribucion_total,
    #                             'currency_id': record.currency_id.id,
    #                             'debit': 0,
    #                             'credit': distribucion_total,
    #                         }),
    #                         (0, 0, {
    #                             'account_id': record.payslip_id.employee_id.department_id.account_dest_id.id,
    #                             'partner_id': record.partner_id.id,
    #                             'name': 'Distribución de pago {0}'.format(record.payment_id.name),
    #                             'amount_currency': distribucion_total,
    #                             'currency_id': record.currency_id.id,
    #                             'debit': distribucion_total,
    #                             'credit': 0,
    #                         }),
    #                     ],
    #                 }
    #                 new_move_id = self.env['account.move'].create(data)
    #                 new_move_id.action_post()
    #
    #             for salary_rule in salary_rule_ids:
    #                 print(salary_rule.name, salary_rule_ids)
    #                 account_debit = salary_rule.account_id
    #                 account_credit = salary_rule.account_id_secondary
    #
    #                 if not account_debit:
    #                     account_debit = record.payslip_id.employee_id.department_id.account_dest_id
    #                 if not account_credit:
    #                     account_credit = record.payslip_id.employee_id.department_id.account_id
    #
    #                 if not account_debit or not account_credit:
    #                     print(salary_rule.name, account_credit, account_credit)
    #                     raise UserError(
    #                         'No se pudieron determinar las cuentas DEBE y HABER. Verifique la configuración del diario.')
    #
    #                 payslip_line_ids = record.payslip_id.line_ids.filtered(lambda x: x.salary_rule_id == salary_rule)
    #                 importe = sum(payslip_line_ids.mapped('total'))
    #
    #                 if importe == 0:
    #                     continue
    #
    #                 data = {
    #                     'date': fields.Date.today(),
    #                     'move_type': 'entry',
    #                     'journal_id': record.journal_id.id,
    #                     'line_ids': [
    #                         (0, 0, {
    #                             'account_id': account_debit.id,
    #                             'partner_id': record.partner_id.id,
    #                             'name': 'Distribución de pago {0}'.format(record.payment_id.name),
    #                             'amount_currency': importe,
    #                             'currency_id': record.currency_id.id,
    #                             'debit': importe,
    #                             'credit': 0,
    #                         }),
    #                         (0, 0, {
    #                             'account_id': account_credit.id,
    #                             'partner_id': record.partner_id.id,
    #                             'name': 'Distribución de pago {0}'.format(record.payment_id.name),
    #                             'amount_currency': -importe,
    #                             'currency_id': record.currency_id.id,
    #                             'debit': 0,
    #                             'credit': importe,
    #                         }),
    #                     ],
    #                 }
    #                 new_move_id = self.env['account.move'].create(data)
    #                 new_move_id.action_post()
    #     return res

    def button_payment_post_second(self):
        res = super(AccountPayment, self).button_payment_post_second()
        for record in self:
            if record.payslip_id:
                salary_rule_ids = record.payslip_id.line_ids.salary_rule_id
                distribucion_rule_ids = salary_rule_ids.filtered(lambda x: x.distribucion_pago)

                if distribucion_rule_ids:
                    distribucion_total = sum(record.payslip_id.line_ids.filtered(
                        lambda x: x.salary_rule_id.id in distribucion_rule_ids.ids).mapped('total'))
                    data = {
                        'date': fields.Date.today(),
                        'move_type': 'entry',
                        'journal_id': record.journal_id.id,
                        'line_ids': [
                            (0, 0, {
                                'account_id': record.payslip_id.employee_id.department_id.account_id.id,
                                'partner_id': record.partner_id.id,
                                'name': 'Distribución de pago {0}'.format(record.payment_id.name),
                                'amount_currency': -distribucion_total,
                                'currency_id': record.currency_id.id,
                                'debit': 0,
                                'credit': distribucion_total,
                            }),
                            (0, 0, {
                                'account_id': record.payslip_id.employee_id.department_id.account_dest_id.id,
                                'partner_id': record.partner_id.id,
                                'name': 'Distribución de pago {0}'.format(record.payment_id.name),
                                'amount_currency': distribucion_total,
                                'currency_id': record.currency_id.id,
                                'debit': distribucion_total,
                                'credit': 0,
                            }),
                        ],
                    }
                    new_move_id = self.env['account.move'].create(data)
                    new_move_id.action_post()

                for salary_rule in salary_rule_ids:
                    # Verifica si not_create_journal_movement está activado
                    if salary_rule.not_create_journal_movement:
                        continue  # Omite la creación de apuntes contables

                    account_debit = salary_rule.account_id
                    account_credit = salary_rule.account_id_secondary

                    if not account_debit:
                        account_debit = record.payslip_id.employee_id.department_id.account_dest_id
                    if not account_credit:
                        account_credit = record.payslip_id.employee_id.department_id.account_id

                    if not account_debit or not account_credit:
                        raise UserError(
                            'No se pudieron determinar las cuentas DEBE y HABER. Verifique la configuración del diario.')

                    payslip_line_ids = record.payslip_id.line_ids.filtered(lambda x: x.salary_rule_id == salary_rule)
                    importe = sum(payslip_line_ids.mapped('total'))

                    if importe == 0:
                        continue

                    data = {
                        'date': fields.Date.today(),
                        'move_type': 'entry',
                        'journal_id': record.journal_id.id,
                        'line_ids': [
                            (0, 0, {
                                'account_id': account_debit.id,
                                'partner_id': record.partner_id.id,
                                'name': 'Distribución de pago {0}'.format(record.payment_id.name),
                                'amount_currency': importe,
                                'currency_id': record.currency_id.id,
                                'debit': importe,
                                'credit': 0,
                            }),
                            (0, 0, {
                                'account_id': account_credit.id,
                                'partner_id': record.partner_id.id,
                                'name': 'Distribución de pago {0}'.format(record.payment_id.name),
                                'amount_currency': -importe,
                                'currency_id': record.currency_id.id,
                                'debit': 0,
                                'credit': importe,
                            }),
                        ],
                    }
                    new_move_id = self.env['account.move'].create(data)
                    new_move_id.action_post()
        return res
