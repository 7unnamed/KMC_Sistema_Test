# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.parser

from odoo import api, models, fields
from odoo.exceptions import UserError

MOTIVO = {
    'muestra': 'Muestra',
    'bonificacion': 'Bonificación',
    'donacion': 'Donación',
    'merma': 'Merma',
}

MESES = {
    1: 'ENERO',
    2: 'FEBRERO',
    3: 'MARZO',
    4: 'ABRIL',
    5: 'MAYO',
    6: 'JUNIO',
    7: 'JULIO',
    8: 'AGOSTO',
    9: 'SEPTIEMBRE',
    10: 'OCTUBRE',
    11: 'NOVIEMBRE',
    12: 'DICIEMBRE',
}


class WizardTransferenciaGratuita(models.TransientModel):
    _name = "wizard.transferencia.gratuita"

    def _default_ano(self):
        ano_actual = fields.Datetime.now().year
        ano_id = self.env['ano'].search([
            ('name', '=', str(ano_actual))
        ])
        if not ano_id:
            for x in range(-1, 2):
                ano = str(ano_actual + x)
                nuevo_ano_id = self.env['ano'].search([
                    ('name', '=', ano)
                ])
                if not nuevo_ano_id:
                    nuevo_ano_id = self.env['ano'].create({
                        'name': ano,
                    })
                    if not ano_id and ano_actual == int(ano):
                        ano_id = nuevo_ano_id
        return ano_id

    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )
    filecontent = fields.Binary(string='Archivo')

    def generar_reporte(self):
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

        total_number_style = wb.add_format({
            'bold': True,
            'bottom': 6,
            'num_format': '0.00',
        })

        ws.write(0, 0, 'Transferencias Gratuitas - Resumen', titulo_style)
        ws.write(2, 0, 'Año: {0}'.format(self.ano_id.name), titulo_style)

        ws.write(4, 0, 'Nº', cabecera_style)
        ws.write(4, 1, 'Mes', cabecera_style)
        ws.write(4, 2, 'Monto total', cabecera_style)
        ws.write(4, 3, 'Base imponible', cabecera_style)
        ws.write(4, 4, 'IGV', cabecera_style)
        ws.write(4, 5, 'Núm. documentos', cabecera_style)
        ws.write(4, 6, 'Motivo', cabecera_style)

        # ws.write(5, 0, '1', data_style)
        # ws.write(5, 1, 'Enero', data_style)
        # ws.write(6, 0, '2', data_style)
        # ws.write(6, 1, 'Febrero', data_style)
        # ws.write(7, 0, '3', data_style)
        # ws.write(7, 1, 'Marzo', data_style)
        # ws.write(8, 0, '4', data_style)
        # ws.write(8, 1, 'Abril', data_style)
        # ws.write(9, 0, '5', data_style)
        # ws.write(9, 1, 'Mayo', data_style)
        # ws.write(10, 0, '6', data_style)
        # ws.write(10, 1, 'Junio', data_style)
        # ws.write(11, 0, '7', data_style)
        # ws.write(11, 1, 'Julio', data_style)
        # ws.write(12, 0, '8', data_style)
        # ws.write(12, 1, 'Agosto', data_style)
        # ws.write(13, 0, '9', data_style)
        # ws.write(13, 1, 'Septiembre', data_style)
        # ws.write(14, 0, '10', data_style)
        # ws.write(14, 1, 'Octubre', data_style)
        # ws.write(15, 0, '11', data_style)
        # ws.write(15, 1, 'Noviembre', data_style)
        # ws.write(16, 0, '12', data_style)
        # ws.write(16, 1, 'Diciembre', data_style)

        move_ids = self.env['account.move'].search([
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
            ('amount_total', '=', 0.00),
            ('invoice_date', '>=', '{0}-01-01'.format(self.ano_id.name)),
            ('invoice_date', '<=', '{0}-12-31'.format(self.ano_id.name)),
        ])

        acumulado = 0
        fila = 0
        ano = int(self.ano_id.name)
        for x in range(1, 13):
            if x == 12:
                mes_final = 1
                ano_final = ano + 1
            else:
                mes_final = x + 1
                ano_final = ano
            fch_inicial = dateutil.parser.parse('{0}-{1:02d}-01'.format(ano, x)).date()
            fch_final = dateutil.parser.parse('{0}-{1:02d}-01'.format(ano_final, mes_final)).date()

            move_filtrada_ids = move_ids.filtered(
                lambda y: fch_inicial <= y.invoice_date < fch_final
            )

            monto_total = sum(move_filtrada_ids.invoice_line_ids.mapped('l10n_pe_edi_price_base'))
            acumulado += monto_total

            ws.write(5 + fila, 0, '{0}'.format(x), data_style)
            ws.write(5 + fila, 1, MESES[x], data_style)
            ws.write(5 + fila, 2, monto_total, data_number_style)
            ws.write(5 + fila, 3, monto_total * 0.82, data_number_style)
            ws.write(5 + fila, 4, monto_total * 0.18, data_number_style)
            ws.write(5 + fila, 5, '{0} documentos'.format(len(move_filtrada_ids)), data_style)
            ws.write(5 + fila, 6, '', data_style)

            fila += 1
            move_desde_venta_ids = self.env['account.move']
            if len(move_filtrada_ids):
                sale_ids = self.env['sale.order'].search([
                    ('invoice_ids', 'in', move_filtrada_ids.ids)
                ])
                for element in MOTIVO:
                    sale_filtrada_ids = sale_ids.filtered(lambda x: x.no_venta == element)
                    if sale_filtrada_ids:
                        invoice_ids = sale_filtrada_ids.invoice_ids
                        move_desde_venta_ids |= invoice_ids
                        monto_detalle = sum(invoice_ids.invoice_line_ids.mapped('l10n_pe_edi_price_base'))
                        ws.write(5 + fila, 0, '', data_style)
                        ws.write(5 + fila, 1, '', data_style)
                        ws.write(5 + fila, 2, monto_detalle, data_number_style)
                        ws.write(5 + fila, 3, monto_detalle * 0.82, data_number_style)
                        ws.write(5 + fila, 4, monto_detalle * 0.18, data_number_style)
                        ws.write(5 + fila, 5, '{0}'.format(len(sale_filtrada_ids)), data_style)
                        ws.write(5 + fila, 6, MOTIVO[element], data_style)
                        fila += 1
            move_restantes_ids = move_filtrada_ids - move_desde_venta_ids
            if move_restantes_ids:
                monto_detalle = sum(move_restantes_ids.invoice_line_ids.mapped('l10n_pe_edi_price_base'))
                ws.write(5 + fila, 0, '', data_style)
                ws.write(5 + fila, 1, '', data_style)
                ws.write(5 + fila, 2, monto_detalle, data_number_style)
                ws.write(5 + fila, 3, monto_detalle * 0.82, data_number_style)
                ws.write(5 + fila, 4, monto_detalle * 0.18, data_number_style)
                ws.write(5 + fila, 5, '{0}'.format(len(move_restantes_ids)), data_style)
                ws.write(5 + fila, 6, '', data_style)
                fila += 1

        ws.write(6 + fila, 2, acumulado, total_number_style)
        ws.write(6 + fila, 3, acumulado * 0.82, total_number_style)
        ws.write(6 + fila, 4, acumulado * 0.18, total_number_style)

        ws.set_column('A:A', 4)
        ws.set_column('B:B', 11)
        ws.set_column('C:E', 15)
        ws.set_column('F:F', 21)
        ws.set_column('G:G', 15)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Transferencia_gratuita_{0}'.format(self.ano_id.name))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.transferencia.gratuita'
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
