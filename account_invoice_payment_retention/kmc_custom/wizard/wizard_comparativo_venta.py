# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardComparativoVenta(models.TransientModel):
    _name = "wizard.comparativo.venta"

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

    ano_inicial_id = fields.Many2one(
        comodel_name='ano',
        string='Año inicial',
    )
    ano_final_id = fields.Many2one(
        comodel_name='ano',
        string='Año final',
        default=_default_ano,
    )
    filecontent = fields.Binary(string='Archivo')

    def generar_reporte(self):
        if int(self.ano_inicial_id.name) > int(self.ano_final_id.name):
            raise UserError('El año inicial no puede ser mayor que el año final')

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

        data_style = wb.add_format({
            'num_format': '0.00',
        })

        total_style = wb.add_format({
            'bold': True,
            'top': 1,
            'bottom': 6,
            'num_format': '0.00',
        })

        anos = []
        for ano in range(int(self.ano_inicial_id.name), int(self.ano_final_id.name) + 1):
            anos.append(ano)

        ws.write(0, 0, 'Comparativo de ventas', titulo_style)
        ws.write(2, 0, 'Reporte de ventas {0} - {1}'.format(self.ano_inicial_id.name, self.ano_final_id.name), titulo_style)

        ws.write(4, 0, 'Mes', cabecera_style)
        for num, ano in enumerate(anos):
            ws.write(4, 1 + num, ano, cabecera_style)
        ws.write(4, 2 + num, 'Variación', cabecera_style)

        ws.write(5, 0, 'Enero')
        ws.write(6, 0, 'Febrero')
        ws.write(7, 0, 'Marzo')
        ws.write(8, 0, 'Abril')
        ws.write(9, 0, 'Mayo')
        ws.write(10, 0, 'Junio')
        ws.write(11, 0, 'Julio')
        ws.write(12, 0, 'Agosto')
        ws.write(13, 0, 'Septiembre')
        ws.write(14, 0, 'Octubre')
        ws.write(15, 0, 'Noviembre')
        ws.write(16, 0, 'Diciembre')
        ws.write(17, 0, 'Total', total_style)

        sale_ids = self.env['sale.order'].search([
            ('state', 'in', ['sale', 'done']),
            ('date_order', '>=', '{}-01-01 05:00:00'.format(self.ano_inicial_id.name)),
            ('date_order', '<', '{}-01-01 05:00:00'.format(int(self.ano_final_id.name) + 1)),
        ])

        ultimo_ano = {}
        penultimo_ano = {}
        for num, ano in enumerate(anos):
            total_ano = 0
            for x in range(1, 13):
                if x == 12:
                    mes_final = 1
                    ano_final = ano + 1
                else:
                    mes_final = x + 1
                    ano_final = ano
                fch_inicial = datetime.strptime('{0}-{1:02d}-01 05:00:00'.format(ano, x), '%Y-%m-%d %H:%M:%S')
                fch_final = datetime.strptime('{0}-{1:02d}-01 05:00:00'.format(ano_final, mes_final), '%Y-%m-%d %H:%M:%S')

                sale_filtrada_ids = sale_ids.filtered(
                    lambda y: fch_inicial <= y.date_order < fch_final
                )
                total = sum(sale_filtrada_ids.mapped('amount_total'))
                total_ano += total
                ws.write(4 + x, 1 + num, total, data_style)

                if str(x) not in ultimo_ano:
                    ultimo_ano[str(x)] = total
                    penultimo_ano[str(x)] = total
                else:
                    penultimo_ano[str(x)] = ultimo_ano[str(x)]
                    ultimo_ano[str(x)] = total

            ws.write(17, 1 + num, total_ano, total_style)

        tot_ultimo_ano = 0
        tot_penultimo_ano = 0
        for x in range(1, 13):
            tot_ultimo_ano += ultimo_ano[str(x)]
            tot_penultimo_ano += penultimo_ano[str(x)]
            ws.write(4 + x, 1 + len(anos), ultimo_ano[str(x)] / penultimo_ano[str(x)] if penultimo_ano[str(x)] else 0.00, data_style)

        ws.write(17, 1 + len(anos), tot_ultimo_ano / tot_penultimo_ano if tot_penultimo_ano else 0.0, total_style)

        ws.set_column('A:F', 20)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Comparativo_venta_{0}_{1}'.format(self.ano_inicial_id.name, self.ano_final_id.name))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.comparativo.venta'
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
