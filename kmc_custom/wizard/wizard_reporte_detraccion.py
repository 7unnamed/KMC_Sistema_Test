# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import calendar
import dateutil.parser

from datetime import datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardReporteDetraccion(models.TransientModel):
    _name = "wizard.reporte.detraccion"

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
    mes = fields.Selection(
        selection=[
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
        ],
        string='Mes'
    )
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

        ws.merge_range('A1:L1', 'REPORTE DE DETRACCIONES', titulo_style)
        ws.write(1, 0, 'TIPO', cabecera_style)
        ws.write(1, 1, 'N° RUC', cabecera_style)
        ws.write(1, 2, 'NOMBRES / RAZON SOCIAL', cabecera_style)
        ws.write(1, 3, 'N° PROFORM', cabecera_style)
        ws.write(1, 4, 'Bs / Ss', cabecera_style)
        ws.write(1, 5, 'CTA PROVEEDOR', cabecera_style)
        ws.write(1, 6, 'IMPORTE', cabecera_style)
        ws.write(1, 7, 'TIPO OPERACIÓN', cabecera_style)
        ws.write(1, 8, 'PERIODO', cabecera_style)
        ws.write(1, 9, 'TIPO', cabecera_style)
        ws.write(1, 10, 'SERIE', cabecera_style)
        ws.write(1, 11, 'NUMERO', cabecera_style)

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
            ('move_type', '=', 'in_invoice'),
            ('tipo_detraccion', '!=', False),
            ('date', '>=', fch_inicio),
            ('date', '<=', fch_fin),
        ])

        bank_id = self.env['res.bank'].search([
            ('name', '=', 'BANCO DE LA NACION'),
        ])
        for num, move_id in enumerate(move_ids):
            cta_banco_nacion = ''
            if bank_id:
                bank_banco_nacion_id = move_id.partner_id.bank_ids.filtered(
                    lambda o: o.bank_id == bank_id
                )
                if bank_banco_nacion_id:
                    cta_banco_nacion = bank_banco_nacion_id.acc_number

            ws.write(2 + num, 0, '{0}'.format('6'), data_style)
            ws.write(2 + num, 1, move_id.partner_id.vat if move_id.partner_id.vat else '', data_style)
            ws.write(2 + num, 2, move_id.partner_id.name if move_id.partner_id.name else '', data_style)
            ws.write(2 + num, 3, '{0}'.format('00'), data_style)
            ws.write(2 + num, 4, move_id.tipo_detraccion.code if move_id.tipo_detraccion.code else '', data_style)
            ws.write(2 + num, 5, cta_banco_nacion, data_style)
            ws.write(2 + num, 6, move_id.monto_detraccion, data_num_style)
            ws.write(2 + num, 7, '{0}'.format('01'), data_style)
            ws.write(2 + num, 8, '{0}{1}'.format(self.ano_id.name, self.mes), data_style)
            ws.write(2 + num, 9, '{0}'.format('01'), data_style)
            ws.write(2 + num, 10, move_id.ref.split('-')[0] if '-' in move_id.ref else '', data_style)
            ws.write(2 + num, 11, move_id.ref.split('-')[1] if '-' in move_id.ref else '', data_style)

        ws.set_row(1, 30)
        ws.set_column('A:L', 15)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Reporte detraccion {0} {1}'.format(self.mes, self.ano_id.name))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.reporte.detraccion'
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
