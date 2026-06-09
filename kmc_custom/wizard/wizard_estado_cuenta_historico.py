# -*- coding: utf-8 -*-

import io
import base64
import xlsxwriter

from dateutil.relativedelta import relativedelta

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardEstadoCuentaHistorico(models.TransientModel):
    _name = 'wizard.estado.cuenta.historico'

    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente',
    )
    filecontent = fields.Binary(string='Archivo')

    def generar_estado_cuenta(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Formato')

        titulo_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'bold': True,
            'bg_color': '#CAEDFB',
        })
        subtitulo_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'bold': True,
            'underline': 1,
        })
        cabecera_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'bold': True,
            'font_color': '#FFFFFF',
            'bg_color': '#002060',
        })
        cabecera_importe_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'bold': True,
            'font_color': '#FFFFFF',
            'bg_color': '#002060',
            'num_format': '#,##0.00_ ;-#,##0.00',
        })
        sub_cabecera_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'bold': True,
            'font_color': '#FFFFFF',
            'bg_color': '#002060',
            'align': 'center',
        })
        data_fondo_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'bg_color': '#CAEDFB',
        })
        fch_fondo_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'bg_color': '#CAEDFB',
            'num_format': 'dd/mm/yyyy',
        })
        importe_fondo_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'bg_color': '#CAEDFB',
            'num_format': '#,##0.00_ ;-#,##0.00',
        })
        data_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
        })
        fch_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'num_format': 'dd/mm/yyyy',
        })
        importe_style = wb.add_format({
            'font_name': 'Tahoma',
            'font_size': 10,
            'num_format': '#,##0.00_ ;-#,##0.00',
        })

        ws.merge_range("B2:F2", "CLIENTE: {0}".format(self.partner_id.name.upper()), titulo_style)
        ws.merge_range("B3:F3", "RUC: {0}".format(self.partner_id.vat.upper()), titulo_style)

        ws.write(4, 1, 'FACTURAS', subtitulo_style)
        ws.write(4, 4, 'FACTURAS VENCIDAS', subtitulo_style)

        ws.write(5, 1, 'TOTAL:', cabecera_style)
        ws.write(5, 4, 'TOTAL:', cabecera_style)

        ws.write(7, 1, 'Fecha de emisión', sub_cabecera_style)
        ws.write(7, 2, 'Factura', sub_cabecera_style)
        ws.write(7, 3, 'Fecha de vencimiento', sub_cabecera_style)
        ws.write(7, 4, 'Importe', sub_cabecera_style)
        ws.write(7, 5, 'Días', sub_cabecera_style)

        move_ids = self.env['account.move'].search([
            ('partner_id', '=', self.partner_id.id),
            ('amount_residual_signed', '!=', 0),
            ('state', '=', 'posted'),
            ('move_type', '=', ['out_invoice', 'out_refund']),
        ])

        fch_hoy = fields.Date.context_today(self)
        tot_fact = 0
        tot_fact_venc = 0
        contador = 0
        for move_id in move_ids:
            dif = relativedelta(fch_hoy, move_id.invoice_date_due)
            meses = abs(dif).month if abs(dif).month else 0
            dias = abs(dif).days
            total_dif = meses * 30 + dias
            if not contador or contador % 2 == 0:
                ws.write(8 + contador, 1, move_id.invoice_date, fch_fondo_style)
                ws.write(8 + contador, 2, move_id.name, data_fondo_style)
                ws.write(8 + contador, 3, move_id.invoice_date_due, fch_fondo_style)
                ws.write(8 + contador, 4, move_id.amount_residual_signed, importe_fondo_style)
                ws.write(8 + contador, 5, total_dif, importe_fondo_style)
            else:
                ws.write(8 + contador, 1, move_id.invoice_date, fch_style)
                ws.write(8 + contador, 2, move_id.name, data_style)
                ws.write(8 + contador, 3, move_id.invoice_date_due, fch_style)
                ws.write(8 + contador, 4, move_id.amount_residual_signed, importe_style)
                ws.write(8 + contador, 5, total_dif, importe_style)
            tot_fact += move_id.amount_residual_signed
            if move_id.invoice_date_due < fch_hoy:
                tot_fact_venc += move_id.amount_residual_signed
            contador += 1

        factura_historica_ids = self.env['kmc.factura.historica'].search([
            ('partner_id', '=', self.partner_id.id),
            ('saldo', '>', 0),
        ])
        for factura_historica_id in factura_historica_ids:
            dif = relativedelta(fch_hoy, factura_historica_id.fecha_vencimiento)
            meses = abs(dif).month if abs(dif).month else 0
            dias = abs(dif).days
            total_dif = meses * 30 + dias
            if not contador or contador % 2 == 0:
                ws.write(8 + contador, 1, factura_historica_id.fecha, fch_fondo_style)
                ws.write(8 + contador, 2, factura_historica_id.comprobante, data_fondo_style)
                ws.write(8 + contador, 3, factura_historica_id.fecha_vencimiento, fch_fondo_style)
                ws.write(8 + contador, 4, factura_historica_id.saldo, importe_fondo_style)
                ws.write(8 + contador, 5, total_dif, importe_fondo_style)
            else:
                ws.write(8 + contador, 1, factura_historica_id.fecha, fch_style)
                ws.write(8 + contador, 2, factura_historica_id.comprobante, data_style)
                ws.write(8 + contador, 3, factura_historica_id.fecha_vencimiento, fch_style)
                ws.write(8 + contador, 4, factura_historica_id.saldo, importe_style)
                ws.write(8 + contador, 5, total_dif, importe_style)
            tot_fact += factura_historica_id.saldo
            if factura_historica_id.fecha_vencimiento < fch_hoy:
                tot_fact_venc += factura_historica_id.saldo
            contador += 1

        ws.write(5, 2, tot_fact, cabecera_importe_style)
        ws.write(5, 5, tot_fact_venc, cabecera_importe_style)

        ws.set_column('B:F', 19)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = 'Estado_cuenta_{0}'.format(self.partner_id.vat)

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.estado.cuenta.historico'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

