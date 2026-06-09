# -*- coding: utf-8 -*-

from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _recompute_payment_terms_lines(self):
        ''' Compute the dynamic payment term lines of the journal entry.'''
        self.ensure_one()
        self = self.with_company(self.company_id)
        in_draft_mode = self != self._origin
        today = fields.Date.context_today(self)
        self = self.with_company(self.journal_id.company_id)

        def _get_payment_terms_computation_date(self):
            ''' Get the date from invoice that will be used to compute the payment terms.
            :param self:    The current account.move record.
            :return:        A datetime.date object.
            '''
            if self.invoice_payment_term_id:
                return self.invoice_date or today
            else:
                return self.invoice_date_due or self.invoice_date or today

        def _get_payment_terms_account(self, payment_terms_lines):
            ''' Get the account from invoice that will be set as receivable / payable account.
            :param self:                    The current account.move record.
            :param payment_terms_lines:     The current payment terms lines.
            :return:                        An account.account record.
            '''
            if payment_terms_lines:
                print('aqui?')
                # Retrieve account from previous payment terms lines in order to allow the user to set a custom one.
                # return payment_terms_lines[0].account_id
                pass
            elif self.partner_id:
                # Retrieve account from partner.
                if self.is_sale_document(include_receipts=True):
                    if self.move_type == 'out_invoice':
                        if self.currency_id.name == 'PEN':
                            if self.journal_id.l10n_latam_document_type_id.code == '03' and self.company_id.boleta_x_cobrar_soles:
                                return self.company_id.boleta_x_cobrar_soles
                            elif self.journal_id.l10n_latam_document_type_id.code == '01' and self.company_id.factura_x_cobrar_soles:
                                return self.company_id.factura_x_cobrar_soles
                        elif self.currency_id.name == 'USD':
                            if self.journal_id.l10n_latam_document_type_id.code == '03' and self.company_id.boleta_x_cobrar_dolares:
                                return self.company_id.boleta_x_cobrar_dolares
                            elif self.journal_id.l10n_latam_document_type_id.code == '01' and self.company_id.factura_x_cobrar_dolares:
                                return self.company_id.factura_x_cobrar_dolares
                    return self.partner_id.property_account_receivable_id
                else:
                    if self.move_type == 'in_invoice':
                        if self.currency_id.name == 'PEN':
                            if self.tipo_documento_compra.code == '02' and self.company_id.cuenta_x_pagar_honorarios_soles:
                                print('entra aqui')
                                return self.company_id.cuenta_x_pagar_honorarios_soles
                            elif self.company_id.cuenta_x_pagar_soles:
                                print('entra por aqui')
                                return self.company_id.cuenta_x_pagar_soles
                        elif self.currency_id.name == 'USD':
                            if self.tipo_documento_compra.code == '02' and self.company_id.cuenta_x_pagar_honorarios_dolares:
                                return self.company_id.cuenta_x_pagar_honorarios_dolares
                            elif self.company_id.cuenta_x_pagar_dolares:
                                return self.company_id.cuenta_x_pagar_dolares
                    return self.partner_id.property_account_payable_id
            else:
                # Search new account.
                domain = [
                    ('company_id', '=', self.company_id.id),
                    ('internal_type', '=',
                     'receivable' if self.move_type in ('out_invoice', 'out_refund', 'out_receipt') else 'payable'),
                    ('deprecated', '=', False),
                ]
                return self.env['account.account'].search(domain, limit=1)

        def _compute_payment_terms(self, date, total_balance, total_amount_currency):
            ''' Compute the payment terms.
            :param self:                    The current account.move record.
            :param date:                    The date computed by '_get_payment_terms_computation_date'.
            :param total_balance:           The invoice's total in company's currency.
            :param total_amount_currency:   The invoice's total in invoice's currency.
            :return:                        A list <to_pay_company_currency, to_pay_invoice_currency, due_date>.
            '''
            if self.invoice_payment_term_id:
                to_compute = self.invoice_payment_term_id.compute(total_balance, date_ref=date,
                                                                  currency=self.company_id.currency_id)
                if self.currency_id == self.company_id.currency_id:
                    # Single-currency.
                    return [(b[0], b[1], b[1]) for b in to_compute]
                else:
                    # Multi-currencies.
                    to_compute_currency = self.invoice_payment_term_id.compute(total_amount_currency, date_ref=date,
                                                                               currency=self.currency_id)
                    return [(b[0], b[1], ac[1]) for b, ac in zip(to_compute, to_compute_currency)]
            else:
                return [(fields.Date.to_string(date), total_balance, total_amount_currency)]

        def _compute_diff_payment_terms_lines(self, existing_terms_lines, account, to_compute):
            ''' Process the result of the '_compute_payment_terms' method and creates/updates corresponding invoice lines.
            :param self:                    The current account.move record.
            :param existing_terms_lines:    The current payment terms lines.
            :param account:                 The account.account record returned by '_get_payment_terms_account'.
            :param to_compute:              The list returned by '_compute_payment_terms'.
            '''
            # As we try to update existing lines, sort them by due date.
            existing_terms_lines = existing_terms_lines.sorted(lambda line: line.date_maturity or today)
            existing_terms_lines_index = 0

            # Recompute amls: update existing line or create new one for each payment term.
            new_terms_lines = self.env['account.move.line']
            for date_maturity, balance, amount_currency in to_compute:
                currency = self.journal_id.company_id.currency_id
                if currency and currency.is_zero(balance) and len(to_compute) > 1:
                    continue

                if existing_terms_lines_index < len(existing_terms_lines):
                    # Update existing line.
                    candidate = existing_terms_lines[existing_terms_lines_index]
                    existing_terms_lines_index += 1
                    candidate.update({
                        'date_maturity': date_maturity,
                        'amount_currency': -amount_currency,
                        'debit': balance < 0.0 and -balance or 0.0,
                        'credit': balance > 0.0 and balance or 0.0,
                    })
                else:
                    # Create new line.
                    create_method = in_draft_mode and self.env['account.move.line'].new or self.env[
                        'account.move.line'].create
                    candidate = create_method({
                        'name': self.payment_reference or '',
                        'debit': balance < 0.0 and -balance or 0.0,
                        'credit': balance > 0.0 and balance or 0.0,
                        'quantity': 1.0,
                        'amount_currency': -amount_currency,
                        'date_maturity': date_maturity,
                        'move_id': self.id,
                        'currency_id': self.currency_id.id,
                        'account_id': account.id,
                        'partner_id': self.commercial_partner_id.id,
                        'exclude_from_invoice_tab': True,
                    })
                new_terms_lines += candidate
                if in_draft_mode:
                    candidate.update(candidate._get_fields_onchange_balance(force_computation=True))
            return new_terms_lines

        existing_terms_lines = self.line_ids.filtered(
            lambda line: line.account_id.user_type_id.type in ('receivable', 'payable'))
        others_lines = self.line_ids.filtered(
            lambda line: line.account_id.user_type_id.type not in ('receivable', 'payable'))
        company_currency_id = (self.company_id or self.env.company).currency_id
        total_balance = sum(others_lines.mapped(lambda l: company_currency_id.round(l.balance)))
        total_amount_currency = sum(others_lines.mapped('amount_currency'))

        if not others_lines:
            self.line_ids -= existing_terms_lines
            return

        computation_date = _get_payment_terms_computation_date(self)
        account = _get_payment_terms_account(self, existing_terms_lines)
        to_compute = _compute_payment_terms(self, computation_date, total_balance, total_amount_currency)
        new_terms_lines = _compute_diff_payment_terms_lines(self, existing_terms_lines, account, to_compute)

        # Remove old terms lines that are no longer needed.
        self.line_ids -= existing_terms_lines - new_terms_lines

        if new_terms_lines:
            self.payment_reference = new_terms_lines[-1].name or ''
            self.invoice_date_due = new_terms_lines[-1].date_maturity

    @api.onchange('tipo_detraccion')
    def _calcula_detraccion(self):
        super(AccountMove, self)._calcula_detraccion()
        for record in self:
            tipo_detraccion = record.tipo_detraccion
            vals = {'tipo_detraccion': tipo_detraccion}
            if tipo_detraccion:
                record.line_ids.filtered(lambda x: x.account_id == record.company_id.cuenta_x_pagar_detraccion).unlink()
                if record.monto_detraccion and record.move_type == 'in_invoice' and record.company_id.cuenta_x_pagar_detraccion and record.company_id.cuenta_x_pagar_soles and record.company_id.cuenta_x_pagar_dolares:
                    por_pagar_id = record.line_ids.filtered(lambda x: x.account_id == record.company_id.cuenta_x_pagar_soles or x.account_id == record.company_id.cuenta_x_pagar_dolares).sorted(key=lambda r: r.date_maturity)
                    if por_pagar_id:
                        if record.currency_id.name == 'PEN':
                            amount_currency = -record.monto_detraccion
                        else:
                            amount_currency = -record.monto_detraccion_usd
                        por_pagar_id = por_pagar_id[0]
                        nuevo_credit = por_pagar_id.credit - record.monto_detraccion
                        por_pagar_id.credit = nuevo_credit
                        por_pagar_id.amount_currency = por_pagar_id.amount_currency - amount_currency
                        vals['line_ids'] = [(0, 0, {
                            'account_id': record.company_id.cuenta_x_pagar_detraccion.id,
                            'credit': record.monto_detraccion,
                            'debit': 0.0,
                            'exclude_from_invoice_tab': True,
                            'currency_id': record.currency_id.id,
                            'amount_currency': amount_currency,
                            'date_maturity': record.invoice_date,
                        })]
            else:
                record._onchange_recompute_dynamic_lines()
            record.write(vals)

    @api.onchange('l10n_pe_edi_percepcion_type_id')
    def _calcula_percepcion(self):
        for record in self:
            tipo_percepcion = record.l10n_pe_edi_percepcion_type_id
            invoice_line_ids = record.invoice_line_ids
            invoice_date = record.invoice_date
            linea = []
            if tipo_percepcion:
                if record.move_type == 'in_invoice':
                    lineas_percepcion_ids = record.line_ids.filtered(
                        lambda o: o.account_id == record.company_id.cuenta_x_pagar_percepcion
                    )
                    for lineas_percepcion_id in lineas_percepcion_ids:
                        linea.append((2, lineas_percepcion_id.id))
                    if record.l10n_pe_edi_total_percepcion and record.company_id.cuenta_x_pagar_percepcion and record.company_id.cuenta_x_pagar_soles and record.company_id.cuenta_x_pagar_dolares:
                        por_pagar_id = record.line_ids.filtered(
                            lambda o: o.account_id == record.company_id.cuenta_x_pagar_soles or
                                      o.account_id == record.company_id.cuenta_x_pagar_dolares
                        ).sorted(key=lambda r: r.date_maturity)
                        if por_pagar_id:
                            # if record.currency_id.name == 'PEN':
                            #     amount_currency = -record.l10n_pe_edi_total_percepcion
                            # else:
                            #     amount_currency = -record.l10n_pe_edi_total_percepcion_usd
                            amount_currency = record.l10n_pe_edi_total_percepcion
                            por_pagar_id = por_pagar_id[0]
                            por_pagar_id.credit = por_pagar_id.credit + amount_currency
                            por_pagar_id.amount_currency = por_pagar_id.amount_currency + amount_currency
                            linea.append((0, 0, {
                                'account_id': record.company_id.cuenta_x_pagar_percepcion.id,
                                'credit': 0.0,
                                'debit': record.l10n_pe_edi_total_percepcion,
                                'exclude_from_invoice_tab': True,
                                'currency_id': record.currency_id.id,
                                'amount_currency': amount_currency,
                                'date_maturity': record.invoice_date,
                            }))
            else:
                record._onchange_recompute_dynamic_lines()
            if linea:
                record.line_ids = linea
                record.invoice_line_ids = invoice_line_ids
                record.invoice_date = invoice_date

    @api.onchange('l10n_pe_edi_retention_type_id')
    def _calcula_retencion(self):
        for record in self:
            tipo_retencion = record.l10n_pe_edi_retention_type_id
            invoice_line_ids = record.invoice_line_ids
            invoice_date = record.invoice_date
            linea = []
            if tipo_retencion:
                if record.move_type == 'in_invoice':
                    lineas_retencion_ids = record.line_ids.filtered(lambda x: x.account_id == record.company_id.cuenta_x_pagar_retencion)
                    for lineas_retencion_id in lineas_retencion_ids:
                        linea.append((2, lineas_retencion_id.id))
                    if record.l10n_pe_edi_total_retention and record.company_id.cuenta_x_pagar_retencion and record.company_id.cuenta_x_pagar_soles and record.company_id.cuenta_x_pagar_dolares:
                        por_pagar_id = record.line_ids.filtered(lambda x: x.account_id == record.company_id.cuenta_x_pagar_soles or x.account_id == record.company_id.cuenta_x_pagar_dolares).sorted(key=lambda r: r.date_maturity)
                        if por_pagar_id:
                            # if record.currency_id.name == 'PEN':
                            #     amount_currency = -record.l10n_pe_edi_total_retention
                            # else:
                            #     amount_currency = -record.l10n_pe_edi_total_retention_usd
                            amount_currency = -record.l10n_pe_edi_total_retention
                            por_pagar_id = por_pagar_id[0]
                            por_pagar_id.credit = por_pagar_id.credit - record.l10n_pe_edi_total_retention
                            por_pagar_id.amount_currency = por_pagar_id.amount_currency - amount_currency
                            linea.append((0, 0, {
                                'account_id': record.company_id.cuenta_x_pagar_retencion.id,
                                'credit': record.l10n_pe_edi_total_retention,
                                'debit': 0.0,
                                'exclude_from_invoice_tab': True,
                                'currency_id': record.currency_id.id,
                                'amount_currency': amount_currency,
                                'date_maturity': record.invoice_date,
                            }))
                if record.move_type == 'out_invoice':
                    lineas_retencion_ids = record.line_ids.filtered(
                        lambda x: x.account_id == record.company_id.cuenta_x_cobrar_retencion
                    )
                    for lineas_retencion_id in lineas_retencion_ids:
                        linea.append((2, lineas_retencion_id.id))
                    if record.l10n_pe_edi_total_retention and record.company_id.cuenta_x_cobrar_retencion:
                        por_cobrar_id = record.line_ids.filtered(lambda x: x.debit).sorted(key=lambda r: r.debit, reverse=True)
                        if por_cobrar_id:
                            amount_currency = record.l10n_pe_edi_total_retention
                            por_cobrar_id = por_cobrar_id[0]
                            por_cobrar_id.debit = por_cobrar_id.debit - record.l10n_pe_edi_total_retention
                            por_cobrar_id.amount_currency = por_cobrar_id.amount_currency - amount_currency
                            linea.append((0, 0, {
                                'account_id': record.company_id.cuenta_x_cobrar_retencion.id,
                                'credit': 0.0,
                                'debit': record.l10n_pe_edi_total_retention,
                                'exclude_from_invoice_tab': True,
                                'currency_id': record.currency_id.id,
                                'amount_currency': amount_currency,
                                'date_maturity': record.invoice_date,
                            }))
            else:
                record._onchange_recompute_dynamic_lines()
            if linea:
                record.line_ids = linea
                record.invoice_line_ids = invoice_line_ids
                record.invoice_date = invoice_date

    @api.onchange('line_ids', 'invoice_payment_term_id', 'invoice_date_due', 'invoice_cash_rounding_id',
                  'invoice_vendor_bill_id')
    def _onchange_recompute_dynamic_lines(self):
        super(AccountMove, self)._onchange_recompute_dynamic_lines()
        if self.tipo_detraccion:
            self._calcula_detraccion()
        if self.l10n_pe_edi_retention_type_id:
            self._calcula_retencion()
        if self.l10n_pe_edi_percepcion_type_id:
            self._calcula_percepcion()

    @api.onchange('invoice_date', 'highest_name', 'company_id')
    def _onchange_invoice_date(self):
        super(AccountMove, self)._onchange_invoice_date()
        if self.tipo_detraccion and self.move_type == 'in_invoice':
            self._calcula_detraccion()
        if self.l10n_pe_edi_retention_type_id and self.move_type == 'in_invoice':
            self._calcula_retencion()
        if self.l10n_pe_edi_percepcion_type_id and self.move_type == 'in_invoice':
            self._calcula_percepcion()
