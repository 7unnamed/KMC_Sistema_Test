# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from dateutil.relativedelta import relativedelta

from odoo import models, fields, api
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    def reporte_venta_por_cobrar(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 12,
            'bold': True,
            'color': '#002060',
        })
        cab_rosada_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'bold': True,
            'color': '#002060',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'bg_color': '#F8CBAD',
        })
        cab_celeste_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'bold': True,
            'color': '#002060',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'bg_color': '#BDD7EE',
        })
        cab_verde_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'bold': True,
            'color': '#002060',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'bg_color': '#C6E0B4',
        })
        cab_crema_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'bold': True,
            'color': '#002060',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'bg_color': '#FFF2CC',
        })
        data_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'color': '#002060',
            'border': 1,
        })
        fch_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'color': '#002060',
            'border': 1,
            'num_format': 'dd/mm/yyyy',
        })
        num_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'color': '#002060',
            'border': 1,
            'num_format': '#,##0.00',
        })

        ws.write(0, 0, self.env.company.name, titulo_style)
        ws.write(2, 0, 'Nº RUC', cab_rosada_style)
        ws.write(2, 1, 'RAZÓN SOCIAL', cab_rosada_style)
        ws.write(2, 2, 'Nº FACTURA', cab_rosada_style)
        ws.write(2, 3, 'Nº G. REMISIÓN', cab_rosada_style)
        ws.write(2, 4, 'Nº NOTA DE CRÉDITO', cab_rosada_style)
        ws.write(2, 5, 'Nº ORDEN DE COMPRA', cab_rosada_style)
        ws.write(2, 6, 'CRÉDITO DIAS', cab_rosada_style)
        ws.write(2, 7, 'FECHA EMISIÓN', cab_rosada_style)
        ws.write(2, 8, 'FECHA VMTO.', cab_rosada_style)
        ws.write(2, 9, 'MONEDA', cab_rosada_style)
        ws.write(2, 10, 'SUBTOTAL $', cab_celeste_style)
        ws.write(2, 11, 'I.G.V. $', cab_celeste_style)
        ws.write(2, 12, 'TOTAL $', cab_celeste_style)
        ws.write(2, 13, 'MONTO NC $', cab_celeste_style)
        ws.write(2, 14, 'TOTAL - NC $', cab_celeste_style)
        ws.write(2, 15, 'RETENCION $', cab_celeste_style)
        ws.write(2, 16, 'MONTO POR COBRAR $', cab_celeste_style)
        ws.write(2, 17, 'MONTO PAGADO $', cab_celeste_style)
        ws.write(2, 18, 'MONTO PENDIENTE $', cab_celeste_style)
        ws.write(2, 19, 'SUBTOTAL S/', cab_verde_style)
        ws.write(2, 20, 'I.G.V. S/', cab_verde_style)
        ws.write(2, 21, 'TOTAL S/', cab_verde_style)
        ws.write(2, 22, 'MONTO NC S/', cab_verde_style)
        ws.write(2, 23, 'TOTAL - NC S/', cab_verde_style)
        ws.write(2, 24, 'RETENCION S/', cab_verde_style)
        ws.write(2, 25, 'MONTO POR COBRAR S/', cab_verde_style)
        ws.write(2, 26, 'MONTO PAGADO S/', cab_verde_style)
        ws.write(2, 27, 'MONTO PENDIENTE S/', cab_verde_style)
        ws.write(2, 28, 'TIPO DE CAMBIO', cab_crema_style)
        ws.write(2, 29, 'VTA DOLARES CONTABLE', cab_crema_style)
        ws.write(2, 30, 'VTA SOLES CONTABLE', cab_crema_style)
        ws.write(2, 31, 'VENTAS EXPRESADO EN SOLES - CONTABLE', cab_rosada_style)

        move_ids = self.search([
            ('move_type', '=', 'out_invoice'),
            ('payment_state', 'in', ['not_paid', 'in_payment', 'partial']),
            ('state', 'in', ['posted'])
        ])

        for num, move_id in enumerate(move_ids):
            nota_credito_id = self.search([
                ('reversed_entry_id', '=', move_id.id),
                ('state', 'in', ['posted']),
            ], limit=1)
            credito_dias = (move_id.invoice_date_due - move_id.invoice_date).days
            usd_subtotal = ''
            usd_igv = ''
            usd_total = ''
            usd_monto_nc = ''
            usd_total_menos_nc = ''
            usd_retencion = ''
            usd_monto_x_cobrar = ''
            usd_monto_pagado = ''
            usd_monto_pendiente = ''
            pen_subtotal = ''
            pen_igv = ''
            pen_total = ''
            pen_monto_nc = ''
            pen_total_menos_nc = ''
            pen_retencion = ''
            pen_monto_x_cobrar = ''
            pen_monto_pagado = ''
            pen_monto_pendiente = ''
            tipo_cambio = ''
            vta_dolares = ''
            vta_soles = ''
            vta_total_soles = ''
            currency_rate_id = self.env['res.currency.rate'].search([
                ('name', '<=', move_id.invoice_date),
            ], order='id desc', limit=1)
            if currency_rate_id:
                tipo_cambio = currency_rate_id.rate_pe
            if move_id.currency_id.name == 'PEN':
                moneda = 'SOLES'
                monto_pen_monto_nc = nota_credito_id.amount_total if nota_credito_id else 0
                monto_pen_total_menos_nc = move_id.amount_total - monto_pen_monto_nc
                monto_pen_retencion = move_id.l10n_pe_edi_total_retention
                monto_pen_monto_pagado = move_id.amount_total - move_id.amount_residual
                pen_subtotal = move_id.amount_untaxed
                pen_igv = move_id.amount_tax
                pen_total = move_id.amount_total
                pen_monto_nc = monto_pen_monto_nc if monto_pen_monto_nc else ''
                pen_total_menos_nc = monto_pen_total_menos_nc
                pen_retencion = monto_pen_retencion if monto_pen_retencion else ''
                pen_monto_x_cobrar = monto_pen_total_menos_nc
                pen_monto_pagado = monto_pen_monto_pagado if monto_pen_monto_pagado else ''
                pen_monto_pendiente = monto_pen_total_menos_nc - monto_pen_monto_pagado
                vta_soles = monto_pen_total_menos_nc - monto_pen_monto_pagado
                vta_total_soles = monto_pen_total_menos_nc - monto_pen_monto_pagado
            else:
                moneda = 'DOLARES'
                monto_usd_monto_nc = nota_credito_id.amount_total if nota_credito_id else 0
                monto_usd_total_menos_nc = move_id.amount_total - monto_usd_monto_nc
                monto_usd_retencion = move_id.l10n_pe_edi_total_retention
                monto_usd_monto_pagado = move_id.amount_total - move_id.amount_residual
                usd_subtotal = move_id.amount_untaxed
                usd_igv = move_id.amount_tax
                usd_total = move_id.amount_total
                usd_monto_nc = monto_usd_monto_nc if monto_usd_monto_nc else ''
                usd_total_menos_nc = monto_usd_total_menos_nc
                usd_retencion = monto_usd_retencion if monto_usd_retencion else ''
                usd_monto_x_cobrar = monto_usd_total_menos_nc
                usd_monto_pagado = monto_usd_monto_pagado if monto_usd_monto_pagado else ''
                usd_monto_pendiente = monto_usd_total_menos_nc - monto_usd_monto_pagado
                if tipo_cambio:
                    vta_dolares = (monto_usd_total_menos_nc - monto_usd_monto_pagado) * tipo_cambio
                    vta_total_soles = (monto_usd_total_menos_nc - monto_usd_monto_pagado) * tipo_cambio

            ws.write(3 + num, 0, move_id.partner_id.vat, data_style)
            ws.write(3 + num, 1, move_id.partner_id.name, data_style)
            ws.write(3 + num, 2, move_id.name, data_style)
            ws.write(3 + num, 3, '', data_style)
            ws.write(3 + num, 4, nota_credito_id.name if nota_credito_id else '', data_style)
            ws.write(3 + num, 5, '', data_style)
            ws.write(3 + num, 6, credito_dias, data_style)
            ws.write(3 + num, 7, move_id.invoice_date, fch_style)
            ws.write(3 + num, 8, move_id.invoice_date_due, fch_style)
            ws.write(3 + num, 9, moneda, data_style)

            ws.write(3 + num, 10, usd_subtotal, num_style)
            ws.write(3 + num, 11, usd_igv, num_style)
            ws.write(3 + num, 12, usd_total, num_style)
            ws.write(3 + num, 13, usd_monto_nc, num_style)
            ws.write(3 + num, 14, usd_total_menos_nc, num_style)
            ws.write(3 + num, 15, usd_retencion, num_style)
            ws.write(3 + num, 16, usd_monto_x_cobrar, num_style)
            ws.write(3 + num, 17, usd_monto_pagado, num_style)
            ws.write(3 + num, 18, usd_monto_pendiente, num_style)

            ws.write(3 + num, 19, pen_subtotal, num_style)
            ws.write(3 + num, 20, pen_igv, num_style)
            ws.write(3 + num, 21, pen_total, num_style)
            ws.write(3 + num, 22, pen_monto_nc, num_style)
            ws.write(3 + num, 23, pen_total_menos_nc, num_style)
            ws.write(3 + num, 24, pen_retencion, num_style)
            ws.write(3 + num, 25, pen_monto_x_cobrar, num_style)
            ws.write(3 + num, 26, pen_monto_pagado, num_style)
            ws.write(3 + num, 27, pen_monto_pendiente, num_style)

            ws.write(3 + num, 28, tipo_cambio, num_style)
            ws.write(3 + num, 29, vta_dolares, num_style)
            ws.write(3 + num, 30, vta_soles, num_style)
            ws.write(3 + num, 31, vta_total_soles, num_style)

        ws.set_row(2, 50)
        ws.set_column('A:AF', 14)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'REGISTRO DE VENTAS POR COBRAR'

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

    def reporte_cuenta_por_pagar(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 12,
            'bold': True,
            'color': '#002060',
        })
        cab_rosada_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'bold': True,
            'color': '#002060',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'bg_color': '#F8CBAD',
        })
        cab_celeste_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'bold': True,
            'color': '#002060',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'bg_color': '#BDD7EE',
        })
        cab_verde_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'bold': True,
            'color': '#002060',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'bg_color': '#C6E0B4',
        })
        cab_crema_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'bold': True,
            'color': '#002060',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'bg_color': '#FFF2CC',
        })
        data_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'color': '#002060',
            'border': 1,
        })
        fch_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'color': '#002060',
            'border': 1,
            'num_format': 'dd/mm/yyyy',
        })
        num_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'color': '#002060',
            'border': 1,
            'num_format': '#,##0.00',
        })

        ws.write(0, 0, self.env.company.name, titulo_style)
        ws.write(2, 0, 'Nº', cab_rosada_style)
        ws.write(2, 1, 'SERVICIO', cab_rosada_style)
        ws.write(2, 2, 'CENTRO DE COSTO', cab_rosada_style)
        ws.write(2, 3, 'Nº RUC EMPRESA', cab_rosada_style)
        ws.write(2, 4, 'RAZON SOCIAL PROVEEDOR', cab_rosada_style)
        ws.write(2, 5, 'TIPO DOC.', cab_rosada_style)
        ws.write(2, 6, 'Nº SERIE', cab_rosada_style)
        ws.write(2, 7, 'Nº CORRELATIVO', cab_rosada_style)
        ws.write(2, 8, 'FECHA NOTA CREDITO', cab_rosada_style)
        ws.write(2, 9, 'Nº NOTA CREDITO', cab_rosada_style)
        ws.write(2, 10, 'FECHA FACTURA', cab_rosada_style)
        ws.write(2, 11, 'REF. Nº FACTURA', cab_rosada_style)
        ws.write(2, 12, 'FORMA DE PAGO', cab_rosada_style)
        ws.write(2, 13, 'FECHA EMISION', cab_rosada_style)
        ws.write(2, 14, 'FECHA VMTO.', cab_rosada_style)
        ws.write(2, 15, 'ESTADO DE PAGO', cab_rosada_style)
        ws.write(2, 16, 'MONEDA', cab_rosada_style)

        ws.write(2, 17, 'SUBTOTAL $', cab_celeste_style)
        ws.write(2, 18, 'I.G.V. $', cab_celeste_style)
        ws.write(2, 19, 'TOTAL $', cab_celeste_style)
        ws.write(2, 20, 'IMPORTE NC $', cab_celeste_style)
        ws.write(2, 21, 'TOTAL - NC $', cab_celeste_style)
        ws.write(2, 22, 'DETRACCION $', cab_celeste_style)
        ws.write(2, 23, 'TOTAL A PAGAR $', cab_celeste_style)
        ws.write(2, 24, 'MONTO PAGADO $', cab_celeste_style)
        ws.write(2, 25, 'MONTO PENDIENTE $', cab_celeste_style)

        ws.write(2, 26, 'SUBTOTAL S/', cab_verde_style)
        ws.write(2, 27, 'I.G.V. S/', cab_verde_style)
        ws.write(2, 28, 'TOTAL S/', cab_verde_style)
        ws.write(2, 29, 'MONTO NC S/', cab_verde_style)
        ws.write(2, 30, 'TOTAL - NC S/', cab_verde_style)
        ws.write(2, 31, 'DETRACCION S/', cab_verde_style)
        ws.write(2, 32, 'TOTAL A PAGAR S/', cab_verde_style)
        ws.write(2, 33, 'MONTO PAGADO S/', cab_verde_style)
        ws.write(2, 34, 'MONTO PENDIENTE S/', cab_verde_style)

        ws.write(2, 35, 'FECHA DE PAGO', cab_crema_style)
        ws.write(2, 36, 'MVTO. BANCO', cab_crema_style)
        ws.write(2, 37, 'BANCO', cab_crema_style)
        ws.write(2, 38, 'MEDIO DE PAGO', cab_crema_style)
        ws.write(2, 39, 'Nº ORDEN DE PAGO', cab_crema_style)

        move_ids = self.search([
            ('move_type', '=', 'in_invoice'),
            ('payment_state', 'in', ['not_paid', 'in_payment', 'partial']),
            ('state', 'in', ['posted'])
        ])

        for num, move_id in enumerate(move_ids):
            servicio = move_id.invoice_line_ids.sorted('id', reverse=True)[0].name
            nota_credito_id = self.search([
                ('reversed_entry_id', '=', move_id.id),
                ('state', 'in', ['posted']),
            ], limit=1)
            usd_subtotal = ''
            usd_igv = ''
            usd_total = ''
            usd_monto_nc = ''
            usd_total_menos_nc = ''
            usd_detraccion = ''
            usd_monto_x_pagar = ''
            usd_monto_pagado = ''
            usd_monto_pendiente = ''
            pen_subtotal = ''
            pen_igv = ''
            pen_total = ''
            pen_monto_nc = ''
            pen_total_menos_nc = ''
            pen_detraccion = ''
            pen_monto_x_pagar = ''
            pen_monto_pagado = ''
            pen_monto_pendiente = ''
            if move_id.currency_id.name == 'PEN':
                try:
                    moneda = 'SOLES'
                    monto_pen_monto_nc = nota_credito_id.amount_total if nota_credito_id else 0
                    monto_pen_total_menos_nc = move_id.amount_total - monto_pen_monto_nc
                    monto_pen_detraccion = move_id.monto_detraccion
                    monto_pen_monto_pagado = move_id.amount_total - move_id.amount_residual
                    pen_subtotal = move_id.amount_untaxed
                    pen_igv = move_id.amount_tax
                    pen_total = move_id.amount_total
                    pen_monto_nc = monto_pen_monto_nc if monto_pen_monto_nc else ''
                    pen_total_menos_nc = monto_pen_total_menos_nc
                    pen_detraccion = monto_pen_detraccion if monto_pen_detraccion else ''
                    pen_monto_x_pagar = monto_pen_total_menos_nc
                    pen_monto_pagado = monto_pen_monto_pagado if monto_pen_monto_pagado else ''
                    pen_monto_pendiente = monto_pen_total_menos_nc - monto_pen_monto_pagado
                except:
                    print('')
            else:
                try:
                    moneda = 'DOLARES'
                    monto_usd_monto_nc = nota_credito_id.amount_total if nota_credito_id else 0
                    monto_usd_total_menos_nc = move_id.amount_total - monto_usd_monto_nc
                    monto_usd_detraccion = move_id.monto_detraccion_usd
                    monto_usd_monto_pagado = move_id.amount_total - move_id.amount_residual
                    usd_subtotal = move_id.amount_untaxed
                    usd_igv = move_id.amount_tax
                    usd_total = move_id.amount_total
                    usd_monto_nc = monto_usd_monto_nc if monto_usd_monto_nc else ''
                    usd_total_menos_nc = monto_usd_total_menos_nc
                    usd_detraccion = monto_usd_detraccion if monto_usd_detraccion else ''
                    usd_monto_x_pagar = monto_usd_total_menos_nc
                    usd_monto_pagado = monto_usd_monto_pagado if monto_usd_monto_pagado else ''
                    usd_monto_pendiente = monto_usd_total_menos_nc - monto_usd_monto_pagado
                except:
                    print('')

            try:
                if move_id.id == 1984:
                    print('')
                ws.write(3 + num, 0, num + 1, data_style)
                ws.write(3 + num, 1, servicio, data_style)
                ws.write(3 + num, 2, move_id.analytic_account_id.name if move_id.analytic_account_id else '', data_style)
                ws.write(3 + num, 3, move_id.partner_id.vat, data_style)
                ws.write(3 + num, 4, move_id.partner_id.name, data_style)
                ws.write(3 + num, 5, move_id.tipo_documento_compra.name if move_id.tipo_documento_compra else '', data_style)
                ws.write(3 + num, 6, move_id.ref.split('-')[0] if move_id.ref and '-' in move_id.ref else '', data_style)
                ws.write(3 + num, 7, move_id.ref.split('-')[1] if move_id.ref and '-' in move_id.ref else '', data_style)
                ws.write(3 + num, 8, nota_credito_id.invoice_date if nota_credito_id else '', fch_style)
                ws.write(3 + num, 9, nota_credito_id.name if nota_credito_id else '', data_style)
                ws.write(3 + num, 10, move_id.invoice_date, data_style)
                ws.write(3 + num, 11, move_id.name, data_style)
                ws.write(3 + num, 12, 'CONTADO' if move_id.invoice_date == move_id.invoice_date_due else 'CREDITO', data_style)
                ws.write(3 + num, 13, move_id.invoice_date, data_style)
                ws.write(3 + num, 14, move_id.invoice_date_due, data_style)
                ws.write(3 + num, 15, 'PAGADO' if move_id.payment_state == 'paid' else 'PENDIENTE', data_style)
                ws.write(3 + num, 16, moneda, data_style)

                ws.write(3 + num, 17, usd_subtotal, num_style)
                ws.write(3 + num, 18, usd_igv, num_style)
                ws.write(3 + num, 19, usd_total, num_style)
                ws.write(3 + num, 20, usd_monto_nc, num_style)
                ws.write(3 + num, 21, usd_total_menos_nc, num_style)
                ws.write(3 + num, 22, usd_detraccion, num_style)
                ws.write(3 + num, 23, usd_monto_x_pagar, num_style)
                ws.write(3 + num, 24, usd_monto_pagado, num_style)
                ws.write(3 + num, 25, usd_monto_pendiente, num_style)

                ws.write(3 + num, 26, pen_subtotal, num_style)
                ws.write(3 + num, 27, pen_igv, num_style)
                ws.write(3 + num, 28, pen_total, num_style)
                ws.write(3 + num, 29, pen_monto_nc, num_style)
                ws.write(3 + num, 30, pen_total_menos_nc, num_style)
                ws.write(3 + num, 31, pen_detraccion, num_style)
                ws.write(3 + num, 32, pen_monto_x_pagar, num_style)
                ws.write(3 + num, 33, pen_monto_pagado, num_style)
                ws.write(3 + num, 34, pen_monto_pendiente, num_style)

                ws.write(3 + num, 35, '', num_style)
                ws.write(3 + num, 36, '', num_style)
                ws.write(3 + num, 37, '', num_style)
                ws.write(3 + num, 38, '', num_style)
                ws.write(3 + num, 39, '', num_style)
            except:
                print('')

        ws.set_row(2, 50)
        ws.set_column('A:AY', 14)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'REGISTRO DE VENTAS POR PAGAR'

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
