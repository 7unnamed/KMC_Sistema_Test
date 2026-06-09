# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.parser

from dateutil.relativedelta import relativedelta

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardGastoServicioTercero(models.TransientModel):
    _name = "wizard.gasto.servicio.tercero"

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

        total_style = wb.add_format({
            'bold': True,
            'border': 1,
            'num_format': '0.00',
        })

        total_number_style = wb.add_format({
            'bold': True,
            'border': 1,
            'num_format': '0.00',
        })

        ws.write(0, 0, 'GASTOS DE SERVICIOS PRESTADOS POR TERCEROS', titulo_style)
        ws.write(1, 0, 'Año: {0}'.format(self.ano_id.name), titulo_style)

        ws.write(3, 0, 'Nº', cabecera_style)
        ws.write(3, 1, 'Cuenta contable // Concepto', cabecera_style)
        ws.write(3, 2, 'Enero', cabecera_style)
        ws.write(3, 3, 'Febrero.', cabecera_style)
        ws.write(3, 4, 'Marzo', cabecera_style)
        ws.write(3, 5, 'Abril', cabecera_style)
        ws.write(3, 6, 'Mayo', cabecera_style)
        ws.write(3, 7, 'Junio', cabecera_style)
        ws.write(3, 8, 'Julio', cabecera_style)
        ws.write(3, 9, 'Agosto', cabecera_style)
        ws.write(3, 10, 'Setiembre', cabecera_style)
        ws.write(3, 11, 'Octubre', cabecera_style)
        ws.write(3, 12, 'Noviembre', cabecera_style)
        ws.write(3, 13, 'Diciembre', cabecera_style)
        ws.write(3, 14, 'Total', cabecera_style)
        ws.write(3, 15, '%', cabecera_style)

        config_gasto_servicio_tercero_id = self.env['config.gasto.servicio.tercero'].search([], limit=1)
        if not config_gasto_servicio_tercero_id:
            raise UserError('No se han configurado las cuentas para este reporte.')

        move_line_ids = self.env['account.move.line'].search([
            ('account_id', 'in', config_gasto_servicio_tercero_id.account_ids.ids),
            ('date', '>=', '{0}-01-01'.format(self.ano_id.name)),
            ('date', '<=', '{0}-12-31'.format(self.ano_id.name)),
        ])
        total = sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))
        total_mes = {}
        num = 0

        for num, account_id in enumerate(config_gasto_servicio_tercero_id.account_ids):
            total_cuenta = 0
            ws.write(4 + num, 0, '{0}'.format(num + 1), data_style)
            ws.write(4 + num, 1, account_id.name, data_style)
            for mes in range(1, 13):
                inicio_mes = dateutil.parser.parse('{0}-{1:02d}-01'.format(self.ano_id.name, mes)).date()
                fin_mes = inicio_mes + relativedelta(months=1)
                move_line_ids = self.env['account.move.line'].search([
                    ('account_id', '=', account_id.id),
                    ('date', '>=', inicio_mes),
                    ('date', '<', fin_mes),
                ])
                total_cuenta += sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))
                ws.write(4 + num, mes + 1, sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit')), data_number_style)
                total_mes[mes] = total_mes.get(mes, 0) + sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))
            ws.write(4 + num, 14, total_cuenta, data_number_style)
            ws.write(4 + num, 15, total_cuenta * 100 / total, data_number_style)

        ws.write(5 + num, 1, 'TOTAL', total_style)
        for mes in range(1, 13):
            ws.write(5 + num, mes + 1, total_mes.get(mes, 0), total_number_style)
        ws.write(5 + num, 14, total, total_number_style)
        ws.write(5 + num, 15, 100, total_number_style)

        ws.set_column('A:A', 4)
        ws.set_column('B:B', 50)
        ws.set_column('C:P', 20)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Gasto_servicio_tercero_{0}'.format(self.ano_id.name))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.gasto.servicio.tercero'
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
