from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FinancingDocument(models.Model):
    _name = 'financing.document'
    _description = 'Documentos de Financiamiento'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Número", readonly=True, default='New', copy=False)
    partner_id = fields.Many2one('res.partner', string="Proveedor", required=True)
    reference = fields.Char(string="Referencia")
    date_document = fields.Date(string="Fecha del documento", required=True, default=fields.Date.context_today)
    date_due = fields.Date(string="Fecha de vencimiento", required=True)
    currency_id = fields.Many2one('res.currency', string="Moneda", required=True,
                                  default=lambda self: self.env.company.currency_id)
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('confirmed', 'Confirmado'),
        ('paid', 'Pagado')
    ], string="Estado", default='draft', tracking=True)

    line_ids = fields.One2many('financing.document.line', 'financing_id', string="Líneas de financiamiento")

    invoice_ids = fields.One2many('account.move', 'financing_id', string="Facturas generadas")

    total_amount = fields.Monetary(string="Total", compute="_compute_total", store=True)
    company_id = fields.Many2one('res.company', string="Compañía", required=True, default=lambda self: self.env.company)

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('financing.document') or 'New'
        return super(FinancingDocument, self).create(vals)

    @api.depends('line_ids.sub_total')
    def _compute_total(self):
        for record in self:
            record.total_amount = sum(record.line_ids.mapped('sub_total'))

    def action_confirm(self):
        """ Confirma el financiamiento y genera las facturas de proveedor """
        for record in self:
            if not record.line_ids:
                raise ValidationError("Debe agregar al menos una línea de financiamiento.")

            record._generate_supplier_invoices()
            record.state = 'confirmed'

    # def _generate_supplier_invoices(self):
    #     """ Crea una factura por cada línea de financiamiento """
    #     invoices = self.env['account.move']
    #
    #     for line in self.line_ids:
    #         invoice_vals = {
    #             'move_type': 'in_invoice',
    #             'partner_id': self.partner_id.id,
    #             'currency_id': self.currency_id.id,
    #             'invoice_date': self.date_document,
    #             'invoice_date_due': self.date_due,
    #             'ref': f"{self.reference} - {line.product_id.name}",
    #             'financing_id': self.id,
    #             'invoice_line_ids': [(0, 0, {
    #                 'product_id': line.product_id.id,
    #                 'quantity': line.quantity,
    #                 'price_unit': line.price,
    #                 'tax_ids': [(6, 0, line.tax_ids.ids)],
    #                 'account_id': line.account_id.id,
    #                 'name': line.label
    #             })]
    #         }
    #
    #         invoice = self.env['account.move'].create(invoice_vals)
    #         invoices += invoice
    #
    #     self.invoice_ids = invoices

    def action_register_payment(self):
        """
        Permite registrar un pago único para todas las facturas asociadas al financiamiento usando el popup nativo de Odoo.
        """
        self.ensure_one()

        if not self.invoice_ids:
            raise ValidationError("No hay facturas asociadas para procesar el pago.")

        if all(inv.payment_state == 'paid' for inv in self.invoice_ids):
            raise ValidationError("Todas las facturas ya están pagadas.")

        return {
            'name': 'Registrar Pago de Financiamiento',
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment.register',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_model': 'account.move',
                'active_ids': self.invoice_ids.ids,
                'default_payment_type': 'outbound',
                'default_partner_id': self.partner_id.id,
                'default_amount': sum(self.invoice_ids.mapped('amount_residual')),
                'default_currency_id': self.currency_id.id,
                'default_communication': self.name,
            }
        }

    # def action_register_payment(self):
    #     """
    #     Crea un solo pago consolidado por el total de todas las facturas asociadas.
    #     """
    #     self.ensure_one()
    #
    #     if not self.invoice_ids:
    #         raise ValidationError("No hay facturas asociadas para procesar el pago.")
    #
    #     unpaid_invoices = self.invoice_ids.filtered(lambda inv: inv.payment_state != 'paid')
    #
    #     if not unpaid_invoices:
    #         raise ValidationError("Todas las facturas ya están pagadas.")
    #
    #     total_amount = sum(unpaid_invoices.mapped('amount_residual'))
    #
    #     payment_vals = {
    #         'payment_type': 'outbound',
    #         'partner_type': 'supplier',
    #         'partner_id': self.partner_id.id,
    #         'amount': total_amount,
    #         'currency_id': self.currency_id.id,
    #         'date': fields.Date.today(),
    #         'journal_id': self.env['account.journal'].search([('type', '=', 'bank')], limit=1).id,
    #         'payment_method_id': self.env.ref('account.account_payment_method_manual_out').id,
    #         'financing_id': self.id,
    #     }
    #
    #     payment = self.env['account.payment'].create(payment_vals)
    #     payment.action_post()
    #
    #     move_lines = unpaid_invoices.mapped('line_ids').filtered(lambda l: l.account_id.internal_type == 'payable')
    #     payment_lines = payment.move_id.line_ids.filtered(lambda l: l.account_id.internal_type == 'liquidity')
    #
    #     (move_lines + payment_lines).reconcile()
    #
    #     return {
    #         'name': "Pago de Financiamiento",
    #         'type': 'ir.actions.act_window',
    #         'res_model': 'account.payment',
    #         'view_mode': 'form',
    #         'res_id': payment.id,
    #         'target': 'current',
    #     }

    def _generate_supplier_invoices(self):
        """ Crea una factura por cada línea de financiamiento y asigna cuentas de haber personalizadas según el producto """
        invoices = self.env['account.move']

        company = self.env.company
        account_haber_interes = company.account_haber_interes
        account_haber_capital = company.account_haber_capital

        product_capital = self.env.ref("brainconsulting_financiamiento.product_capital_fin",
                                       raise_if_not_found=False).product_variant_id
        product_interes = self.env.ref("brainconsulting_financiamiento.product_interest_fin",
                                       raise_if_not_found=False).product_variant_id

        doc_financiamiento = self.env.ref("brainconsulting_financiamiento.l10n_pe_edi_catalog_01_98")

        for line in self.line_ids:
            if line.product_id.id == product_interes.id:
                account_haber = account_haber_interes
            elif line.product_id.id == product_capital.id:
                account_haber = account_haber_capital
            else:
                raise ValidationError(
                    f"El producto {line.product_id.name} (ID: {line.product_id.id}) no está categorizado como Capital o Intereses. "
                    f"Producto Intereses esperado ID: {product_interes.id}, Producto Capital esperado ID: {product_capital.id}"
                )

            if not account_haber or account_haber.user_type_id.type != 'payable':
                raise ValidationError(
                    f"La cuenta {account_haber.name} seleccionada no es válida. Debe ser una cuenta de tipo 'Por Pagar'.")

            invoice_vals = {
                'move_type': 'in_invoice',
                'partner_id': self.partner_id.id,
                'currency_id': self.currency_id.id,
                'invoice_date': self.date_document,
                'invoice_date_due': self.date_due,
                'tipo_documento_compra': doc_financiamiento,
                'ref': f"{self.name} - {line.product_id.name}",
                'financing_id': self.id,
                'invoice_line_ids': [
                    (0, 0, {
                        'product_id': line.product_id.id,
                        'quantity': line.quantity,
                        'price_unit': line.price,
                        'tax_ids': [(6, 0, line.tax_ids.ids)],
                        'account_id': line.account_id.id,
                        'name': line.label,
                    }),
                ]
            }

            invoice = self.env['account.move'].create(invoice_vals)

            for move_line in invoice.line_ids.filtered(lambda l: l.credit > 0):
                move_line.account_id = account_haber.id

            invoice.action_post()

            invoices += invoice

        self.invoice_ids = invoices

    def _check_invoices_paid(self):
        """ Verifica si todas las facturas vinculadas están pagadas y actualiza el estado del financiamiento """
        for record in self:
            if record.state == 'confirmed':
                all_paid = all(
                    invoice.state == 'posted' and invoice.payment_state == 'paid' for invoice in record.invoice_ids)
                if all_paid:
                    record.state = 'paid'

    def action_view_invoices(self):
        """ Abre la vista de facturas filtrando solo las asociadas a este financiamiento """
        self.sudo().ensure_one()
        self.sudo()._check_invoices_paid()
        action = self.env.ref('account.action_move_in_invoice_type').sudo().read()[0]
        action['domain'] = [('id', 'in', self.invoice_ids.ids)]
        action['context'] = {
            'default_move_type': 'in_invoice',
            'default_partner_id': self.partner_id.id,
            'default_financing_id': self.id
        }
        return action


class FinancingDocumentLine(models.Model):
    _name = 'financing.document.line'
    _description = 'Líneas de financiamiento'

    financing_id = fields.Many2one('financing.document', string="Documento de financiamiento", ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Producto", required=True)
    label = fields.Char(string="Etiqueta", required=True)
    quantity = fields.Float(string="Cantidad", default=1, required=True)
    price = fields.Monetary(string="Precio unitario", required=True)
    tax_ids = fields.Many2many('account.tax', string="Impuestos")
    sub_total = fields.Monetary(string="Subtotal", compute="_compute_sub_total", store=True)
    account_id = fields.Many2one('account.account', string="Cuenta contable DEBE", required=True)
    # account_credit_id = fields.Many2one('account.account', string="Cuenta contable HABER", required=True)
    partner_id = fields.Many2one(related='financing_id.partner_id', store=True)
    currency_id = fields.Many2one(related='financing_id.currency_id', store=True)

    @api.depends('quantity', 'price')
    def _compute_sub_total(self):
        for record in self:
            record.sub_total = record.quantity * record.price


class AccountMove(models.Model):
    _inherit = 'account.move'

    financing_id = fields.Many2one('financing.document', string="Documento de Financiamiento")

    def action_view_financing(self):
        """ Abre el documento de financiamiento relacionado """
        self.ensure_one()
        action = self.env.ref('brainconsulting_financiamiento.action_financing_document').read()[0]
        action['domain'] = [('id', '=', self.financing_id.id)]
        return action

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    financing_id = fields.Many2one('financing.document', string="Documento de Financiamiento")

    def action_post(self):
        """
        Sobreescribe el método de validación de pagos para marcar el financiamiento como pagado si todas las facturas están liquidadas.
        """
        res = super(AccountPayment, self).action_post()
        for payment in self:
            if payment.financing_id:
                payment.financing_id.sudo()._check_invoices_paid()
        return res


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    def action_create_payments(self):
        payments = super(AccountPaymentRegister, self).action_create_payments()
        return {'type': 'ir.actions.act_window_close'}

