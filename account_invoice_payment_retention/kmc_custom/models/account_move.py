# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.parser

from odoo import api, fields, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _compute_status(self):
        for record in self:
            if record.amount_residual == 0:
                record.status = 'cobrado'
            elif record.amount_residual > 0 and record.invoice_date_due < fields.Date.today():
                record.status = 'vencido_pendiente'
            else:
                record.status = 'no_vencido'

    @api.depends('amount_residual', 'amount_total')
    def _compute_por_deuda(self):
        for record in self:
            if record.amount_residual:
                if record.move_type in ['in_invoice', 'in_refund']:
                    record.por_deuda = record.amount_residual_signed / record.amount_total_signed * 100
                else:
                    record.por_deuda = (record.amount_total - record.amount_residual) / record.amount_total * 100
            else:
                if record.move_type in ['in_invoice', 'in_refund']:
                    record.por_deuda = 0
                else:
                    record.por_deuda = 100

    estado_cliente = fields.Selection(
        related='partner_id.estado',
        string='Estado del cliente',
        readonly=True,
    )
    por_deuda = fields.Float(
        compute='_compute_por_deuda',
        string='% Deuda',
    )
    status = fields.Selection(selection=[
        ('cobrado', 'Cobrado'),
        ('vencido_pendiente', 'Vencido pendiente'),
        ('no_vencido', 'No vencido'),
    ], string='Status', compute='_compute_status')
    concepto = fields.Char(string='Concepto')
    tipo_forma_pago = fields.Selection(selection=[
        ('contado', 'Contado'),
        ('credito', 'Crédito'),
    ], string='Tipo de pago', default='contado')
    centro_costo_id = fields.Many2one(
        comodel_name='account.analytic.account',
        string='Centro de costos',
    )
    invoice_date = fields.Date(
        default=fields.Date.context_today
    )
    mensaje = fields.Char(
        related='partner_id.mensaje',
        string='Mensaje',
        readonly=True,
    )

    @api.onchange('invoice_payment_term_id')
    def _onchange_kmc_custom_invoice_payment_term_id(self):
        tipo_forma_pago = 'contado'
        if self.invoice_payment_term_id:
            if len(self.invoice_payment_term_id.line_ids) > 1 or self.invoice_payment_term_id.line_ids[0].days > 0:
                tipo_forma_pago = 'credito'
        self.tipo_forma_pago = tipo_forma_pago

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        res = super(AccountMove, self)._onchange_partner_id()
        if self.partner_id:
            self.invoice_payment_term_id = self.partner_id.invoice_payment_term_id.id
            if self.partner_id.user_id:
                self.usuario_responsable = self.partner_id.user_id
        return res

    def action_open_linea_credito(self):
        fecha = fields.Datetime.now()
        move_ids = self.env['account.move'].search([
            ('move_type', 'in', ['out_invoice', 'out_refund']),
        ])
        partner_ids = move_ids.mapped('partner_id')
        data = []
        for partner in partner_ids:
            avance_linea = sum(move_ids.filtered(lambda x: x.partner_id.id == partner.id and x.amount_residual_signed).mapped('amount_residual_signed'))
            if partner.linea_credito:
                avance_por = avance_linea / partner.linea_credito * 100
            else:
                avance_por = 0
            data.append({
                'fecha': fecha,
                'partner_id': partner.id,
                'linea_credito': partner.linea_credito,
                'avance_linea': avance_linea,
                'avance_por': avance_por,
            })
        self.env['wizard.linea.credito'].create(data)
        return {
            'type': 'ir.actions.act_window',
            'name': 'Línea de crédito',
            'res_model': 'wizard.linea.credito',
            'view_mode': 'tree',
            'target': 'main',
            'domain': [('fecha', '=', fecha)],
        }

    def action_cuenta_por_cobrar(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 18,
            'bold': True,
        })

        cabecera_style = wb.add_format({
            'bold': True,
            'font_size': 13,
            'align': 'center',
            'border': 1,
        })

        data_number_style = wb.add_format({
            'num_format': '0.00',
            'border': 1,
        })

        data_style = wb.add_format({
            'border': 1,
        })

        total_data_style = wb.add_format({
            'bold': True,
            'bottom': 6,
        })

        total_number_style = wb.add_format({
            'bold': True,
            'bottom': 6,
            'num_format': '0.00',
        })

        ws.write(0, 0, 'Cuentas por cobrar', titulo_style)

        ws.write(2, 0, 'Nº', cabecera_style)
        ws.write(2, 1, 'Nombre', cabecera_style)
        ws.write(2, 2, 'Pendientes vencidos (S/)', cabecera_style)
        ws.write(2, 3, 'Pendientes vencidos (USD)', cabecera_style)
        ws.write(2, 4, 'Pendiente (S/)', cabecera_style)
        ws.write(2, 5, 'Pendiente (USD)', cabecera_style)
        ws.write(2, 6, 'Cobrado (S/)', cabecera_style)
        ws.write(2, 7, 'Cobrado (USD)', cabecera_style)
        ws.write(2, 8, 'Total (S/)', cabecera_style)
        ws.write(2, 9, 'Total (USD)', cabecera_style)

        move_ids = self.search([
            ('move_type', '=', 'out_invoice'),
            ('amount_residual', '>', 0.0),
            # ('invoice_date_due', '<', fields.Date.context_today(self)),
        ])
        if move_ids:
            # total = sum(move_ids.mapped('amount_residual'))
            total_soles_vencido = 0
            total_usd_vencido = 0
            total_soles = 0
            total_usd = 0
            total_cobrado_soles = 0
            total_cobrado_usd = 0
            total_soles_total = 0
            total_usd_total = 0
            partner_ids = move_ids.partner_id
            for num, partner_id in enumerate(partner_ids):
                move_filtrada_ids = move_ids.filtered(
                    lambda x: x.partner_id == partner_id
                )
                # total_cliente = sum(move_filtrada_ids.mapped('amount_residual'))
                ws.write(3 + num, 0, '{0}'.format(num + 1), data_style)
                ws.write(3 + num, 1, partner_id.name, data_style)

                move_filtrada_soles_vencido_ids = move_filtrada_ids.filtered(
                    lambda x: x.currency_id.name == 'PEN' and
                              x.invoice_date_due < fields.Date.context_today(self)
                )
                soles_vencido = sum(move_filtrada_soles_vencido_ids.mapped('amount_residual'))
                total_soles_vencido += soles_vencido
                ws.write(3 + num, 2, soles_vencido, data_number_style)

                move_filtrada_usd_vencido_ids = move_filtrada_ids.filtered(
                    lambda x: x.currency_id.name == 'USD' and
                              x.invoice_date_due < fields.Date.context_today(self)
                )
                usd_vencido = sum(move_filtrada_usd_vencido_ids.mapped('amount_residual'))
                total_usd_vencido += usd_vencido
                ws.write(3 + num, 3, usd_vencido, data_number_style)

                move_filtrada_soles_ids = move_filtrada_ids.filtered(
                    lambda x: x.currency_id.name == 'PEN' and
                              x.invoice_date_due >= fields.Date.context_today(self)
                )
                soles = sum(move_filtrada_soles_ids.mapped('amount_residual'))
                total_soles += soles
                ws.write(3 + num, 4, soles, data_number_style)

                move_filtrada_usd_ids = move_filtrada_ids.filtered(
                    lambda x: x.currency_id.name == 'USD' and
                              x.invoice_date_due >= fields.Date.context_today(self)
                )
                usd = sum(move_filtrada_usd_ids.mapped('amount_residual'))
                total_usd += usd
                ws.write(3 + num, 5, usd, data_number_style)

                move_cobrado_soles_ids = self.search([
                    ('move_type', '=', 'out_invoice'),
                    ('currency_id.name', '=', 'PEN'),
                    ('partner_id', '=', partner_id.id),
                ])
                cobrado_soles = sum(move_cobrado_soles_ids.mapped('amount_total')) - sum(move_cobrado_soles_ids.mapped('amount_residual'))
                total_cobrado_soles += cobrado_soles
                ws.write(3 + num, 6, cobrado_soles, data_number_style)

                move_cobrado_usd_ids = self.search([
                    ('move_type', '=', 'out_invoice'),
                    ('currency_id.name', '=', 'USD'),
                    ('partner_id', '=', partner_id.id),
                ])
                cobrado_usd = sum(move_cobrado_usd_ids.mapped('amount_total')) - sum(move_cobrado_usd_ids.mapped('amount_residual'))
                total_cobrado_usd += cobrado_usd
                ws.write(3 + num, 7, cobrado_usd, data_number_style)

                total_soles_total += soles_vencido + soles
                total_usd_total += usd_vencido + usd
                ws.write(3 + num, 8, soles_vencido + soles, data_number_style)
                ws.write(3 + num, 9, usd_vencido + usd, data_number_style)

            ws.write(5 + num, 1, 'Total', total_data_style)
            ws.write(5 + num, 2, total_soles_vencido, total_number_style)
            ws.write(5 + num, 3, total_usd_vencido, total_number_style)
            ws.write(5 + num, 4, total_soles, total_number_style)
            ws.write(5 + num, 5, total_usd, total_number_style)
            ws.write(5 + num, 6, total_cobrado_soles, total_number_style)
            ws.write(5 + num, 7, total_cobrado_usd, total_number_style)
            ws.write(5 + num, 8, total_soles_total, total_number_style)
            ws.write(5 + num, 9, total_usd_total, total_number_style)

        ws.set_column('A:A', 5)
        ws.set_column('B:B', 60)
        ws.set_column('C:J', 30)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Cuenta_por_cobrar'

            if temporal_id:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=archivo.temporal'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            temporal_id.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def action_cuenta_por_pagar(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 18,
            'bold': True,
        })

        cabecera_style = wb.add_format({
            'bold': True,
            'font_size': 13,
            'align': 'center',
            'border': 1,
        })

        data_number_style = wb.add_format({
            'num_format': '0.00',
            'border': 1,
        })

        data_style = wb.add_format({
            'border': 1,
        })

        total_data_style = wb.add_format({
            'bold': True,
            'bottom': 6,
        })

        total_number_style = wb.add_format({
            'bold': True,
            'bottom': 6,
            'num_format': '0.00',
        })

        ws.write(0, 0, 'Cuentas por pagar', titulo_style)

        ws.write(2, 0, 'Nº', cabecera_style)
        ws.write(2, 1, 'Nombre', cabecera_style)
        ws.write(2, 2, 'Pendientes vencidos (S/)', cabecera_style)
        ws.write(2, 3, 'Pendientes vencidos (USD)', cabecera_style)
        ws.write(2, 4, 'Pendiente (S/)', cabecera_style)
        ws.write(2, 5, 'Pendiente (USD)', cabecera_style)
        ws.write(2, 6, 'Pagado (S/)', cabecera_style)
        ws.write(2, 7, 'Pagado (USD)', cabecera_style)
        ws.write(2, 8, 'Total (S/)', cabecera_style)
        ws.write(2, 9, 'Total (USD)', cabecera_style)

        move_ids = self.search([
            ('move_type', '=', 'in_invoice'),
            ('amount_residual', '>', 0.0),
            # ('invoice_date_due', '<', fields.Date.context_today(self)),
        ])
        if move_ids:
            # total = sum(move_ids.mapped('amount_residual'))
            total_soles_vencido = 0
            total_usd_vencido = 0
            total_soles = 0
            total_usd = 0
            total_cobrado_soles = 0
            total_cobrado_usd = 0
            total_soles_total = 0
            total_usd_total = 0
            partner_ids = move_ids.partner_id
            for num, partner_id in enumerate(partner_ids):
                move_filtrada_ids = move_ids.filtered(
                    lambda x: x.partner_id == partner_id
                )
                # total_cliente = sum(move_filtrada_ids.mapped('amount_residual'))
                ws.write(3 + num, 0, '{0}'.format(num + 1), data_style)
                ws.write(3 + num, 1, partner_id.name, data_style)

                move_filtrada_soles_vencido_ids = move_filtrada_ids.filtered(
                    lambda x: x.currency_id.name == 'PEN' and
                              x.invoice_date_due < fields.Date.context_today(self)
                )
                soles_vencido = sum(move_filtrada_soles_vencido_ids.mapped('amount_residual'))
                total_soles_vencido += soles_vencido
                ws.write(3 + num, 2, soles_vencido, data_number_style)

                move_filtrada_usd_vencido_ids = move_filtrada_ids.filtered(
                    lambda x: x.currency_id.name == 'USD' and
                              x.invoice_date_due < fields.Date.context_today(self)
                )
                usd_vencido = sum(move_filtrada_usd_vencido_ids.mapped('amount_residual'))
                total_usd_vencido += usd_vencido
                ws.write(3 + num, 3, usd_vencido, data_number_style)

                move_filtrada_soles_ids = move_filtrada_ids.filtered(
                    lambda x: x.currency_id.name == 'PEN' and
                              x.invoice_date_due >= fields.Date.context_today(self)
                )
                soles = sum(move_filtrada_soles_ids.mapped('amount_residual'))
                total_soles += soles
                ws.write(3 + num, 4, soles, data_number_style)

                move_filtrada_usd_ids = move_filtrada_ids.filtered(
                    lambda x: x.currency_id.name == 'USD' and
                              x.invoice_date_due >= fields.Date.context_today(self)
                )
                usd = sum(move_filtrada_usd_ids.mapped('amount_residual'))
                total_usd += usd
                ws.write(3 + num, 5, usd, data_number_style)

                move_cobrado_soles_ids = self.search([
                    ('move_type', '=', 'in_invoice'),
                    ('currency_id.name', '=', 'PEN'),
                    ('partner_id', '=', partner_id.id),
                ])
                cobrado_soles = sum(move_cobrado_soles_ids.mapped('amount_total')) - sum(move_cobrado_soles_ids.mapped('amount_residual'))
                total_cobrado_soles += cobrado_soles
                ws.write(3 + num, 6, cobrado_soles, data_number_style)

                move_cobrado_usd_ids = self.search([
                    ('move_type', '=', 'in_invoice'),
                    ('currency_id.name', '=', 'USD'),
                    ('partner_id', '=', partner_id.id),
                ])
                cobrado_usd = sum(move_cobrado_usd_ids.mapped('amount_total')) - sum(move_cobrado_usd_ids.mapped('amount_residual'))
                total_cobrado_usd += cobrado_usd
                ws.write(3 + num, 7, cobrado_usd, data_number_style)

                total_soles_total += soles_vencido + soles
                total_usd_total += usd_vencido + usd
                ws.write(3 + num, 8, soles_vencido + soles, data_number_style)
                ws.write(3 + num, 9, usd_vencido + usd, data_number_style)

            ws.write(5 + num, 1, 'Total', total_data_style)
            ws.write(5 + num, 2, total_soles_vencido, total_number_style)
            ws.write(5 + num, 3, total_usd_vencido, total_number_style)
            ws.write(5 + num, 4, total_soles, total_number_style)
            ws.write(5 + num, 5, total_usd, total_number_style)
            ws.write(5 + num, 6, total_cobrado_soles, total_number_style)
            ws.write(5 + num, 7, total_cobrado_usd, total_number_style)
            ws.write(5 + num, 8, total_soles_total, total_number_style)
            ws.write(5 + num, 9, total_usd_total, total_number_style)

        ws.set_column('A:A', 5)
        ws.set_column('B:B', 60)
        ws.set_column('C:J', 30)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Cuenta_por_pagar'

            if temporal_id:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=archivo.temporal'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            temporal_id.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def report_get_sale_id(self):
        sale_ids = self.env['sale.order'].search([
            ('invoice_ids', 'in', self.ids)
        ])
        return ', '.join(sale_ids.mapped('name'))

    @api.model
    def _search_default_journal(self, journal_types):
        journal_id = super(AccountMove, self)._search_default_journal(journal_types)
        if 'sale' in journal_types and self.env.user.property_journal_id:
            return self.env.user.property_journal_id
        return journal_id

    def get_observaciones(self):
        observaciones = ''
        if self.narration:
            observaciones = '{0} -'.format(self.narration)
        if self.usuario_responsable:
            observaciones = '{0} EJECUTIVO: {1} -'.format(
                observaciones,
                self.usuario_responsable.name,
            )
        sale_ids = self.report_get_sale_id()
        if sale_ids:
            observaciones = '{0} NÚM. DE PEDIDO: {1}'.format(
                observaciones,
                sale_ids,
            )
        return observaciones