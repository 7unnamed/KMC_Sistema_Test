# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import calendar
import dateutil.parser

from datetime import datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardComprobanteRetencion(models.TransientModel):
    _name = "wizard.comprobante.retencion"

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
    mes = fields.Selection(selection=[
        ('01', 'Enero'),
        ('02', 'Febrero'),
        ('03', 'Marzo'),
        ('04', 'Abril'),
        ('05', 'Mayo'),
        ('06', 'Junio'),
        ('07', 'Julio'),
        ('08', 'Agosto'),
        ('09', 'Septiembre'),
        ('10', 'Octubre'),
        ('11', 'Noviembre'),
        ('12', 'Diciembre'),
    ])
    filecontent = fields.Binary(string='Archivo')

    def generar_reporte(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Arial',
            'align': 'center',
            'font_size': 12,
            'bold': True,
            'font_color': '#FFFFFF',
            'bg_color': '#002060',
        })

        cabecera_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
            'border': 1,
            'font_color': '#FFFFFF',
            'bg_color': '#31869B',
        })

        data_style = wb.add_format({
            'border': 1,
        })

        data_num_style = wb.add_format({
            'border': 1,
            'num_format': '0.00',
        })

        data_fch_style = wb.add_format({
            'border': 1,
            'num_format': 'dd/mm/yyyy',
        })

        ws.merge_range('A1:J1', 'COMPROBANTES DE RETENCIÓN', titulo_style)
        ws.write(1, 0, 'RUC del agente de retención', cabecera_style)
        ws.write(1, 1, 'Serie del comprobante de retención', cabecera_style)
        ws.write(1, 2, 'Número del comprobante de retención', cabecera_style)
        ws.write(1, 3, 'Fecha de emisión del comprobante de retención', cabecera_style)
        ws.write(1, 4, 'Monto del comprobante de retencion', cabecera_style)
        ws.write(1, 5, 'Tipo del comprobante de pago', cabecera_style)
        ws.write(1, 6, 'Serie del comprbante de pago', cabecera_style)
        ws.write(1, 7, 'Número del comprobante de pago', cabecera_style)
        ws.write(1, 8, 'Fecha de emisión del comprobante de pago', cabecera_style)
        ws.write(1, 9, 'Valor total del comprobante de pago', cabecera_style)

        ultimo_dia = calendar.monthrange(int(self.ano_id.name), int(self.mes))[1]
        fch_inicio = dateutil.parser.parse('{0}-{1}-01'.format(
            self.ano_id.name,
            self.mes
        )).date()
        fch_fin = dateutil.parser.parse('{0}-{1}-{2}'.format(
            self.ano_id.name,
            self.mes,
            ultimo_dia
        )).date()
        move_ids = self.env['account.move'].search([
            ('state', '=', 'posted'),
            ('move_type', '=', 'out_invoice'),
            ('l10n_pe_edi_retention_type_id', '!=', False),
            ('invoice_date', '>=', fch_inicio),
            ('invoice_date', '<=', fch_fin),
        ])

        for num, move_id in enumerate(move_ids):
            pago_id = self.env['account.payment'].search([]).filtered(
                lambda o: move_id in o.reconciled_invoice_ids
            )
            ws.write(2 + num, 0, move_id.partner_id.vat, data_style)
            ws.write(2 + num, 1, pago_id.retencion_serie if pago_id.retencion_serie else '', data_style)
            ws.write(2 + num, 2, pago_id.retencion_correlativo if pago_id.retencion_correlativo else '', data_style)
            ws.write(2 + num, 3, pago_id.retencion_fecha if pago_id.retencion_fecha else '', data_fch_style)
            ws.write(2 + num, 4, move_id.l10n_pe_edi_total_retention, data_num_style)
            ws.write(2 + num, 5, move_id.l10n_latam_document_type_id.code, data_style)
            ws.write(2 + num, 6, move_id.name.split('-')[0], data_style)
            ws.write(2 + num, 7, move_id.name.split('-')[1], data_style)
            ws.write(2 + num, 8, move_id.invoice_date, data_fch_style)
            ws.write(2 + num, 9, move_id.amount_total, data_num_style)

        ws.set_row(1, 30)
        ws.set_column('A:J', 15)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Comprobante_retencion_{0}_{1}'.format(self.mes, self.ano_id.name))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.comprobante.retencion'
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
