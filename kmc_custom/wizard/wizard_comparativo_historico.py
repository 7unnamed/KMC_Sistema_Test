# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardComparativoHistorico(models.TransientModel):
    _name = "wizard.comparativo.historico"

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

        anos = []
        for ano in range(int(self.ano_inicial_id.name), int(self.ano_final_id.name) + 1):
            anos.append(ano)

        ws.write(0, 0, 'Comparativo Histórico', titulo_style)

        ws.write(4, 0, 'Producto', cabecera_style)
        ws.write(4, 1, 'Marca', cabecera_style)
        ws.write(4, 2, 'Familia', cabecera_style)
        ws.write(4, 3, 'Subfamilia', cabecera_style)
        ws.write(4, 4, 'Categoría', cabecera_style)
        ws.write(4, 5, 'Cliente', cabecera_style)

        for num, ano in enumerate(anos):
            ws.merge_range('{0}3:{1}3'.format(self.num2col(7 + 24*num), self.num2col(30 + 24*num)), 'Año {0}'.format(ano), cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(7 + 24*num), self.num2col(8 + 24*num)), 'Enero', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(9 + 24*num), self.num2col(10 + 24*num)), 'Febrero', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(11 + 24*num), self.num2col(12 + 24*num)), 'Marzo', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(13 + 24*num), self.num2col(14 + 24*num)), 'Abril', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(15 + 24*num), self.num2col(16 + 24*num)), 'Mayo', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(17 + 24*num), self.num2col(18 + 24*num)), 'Junio', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(19 + 24*num), self.num2col(20 + 24*num)), 'Julio', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(21 + 24*num), self.num2col(22 + 24*num)), 'Agosto', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(23 + 24*num), self.num2col(24 + 24*num)), 'Septiembre', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(25 + 24*num), self.num2col(26 + 24*num)), 'Octubre', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(27 + 24*num), self.num2col(28 + 24*num)), 'Noviembre', cabecera_style)
            ws.merge_range('{0}4:{1}4'.format(self.num2col(29 + 24*num), self.num2col(30 + 24*num)), 'Diciembre', cabecera_style)

            for x in range(0, 12):
                ws.write(4, 6 + 24*num + 2*x, 'Unidades', cabecera_style)
                ws.write(4, 7 + 24*num + 2*x, 'Importe', cabecera_style)

        sale_ids = self.env['sale.order'].search([
            ('state', 'in', ['sale', 'done']),
            ('date_order', '>=', '{}-01-01 05:00:00'.format(self.ano_inicial_id.name)),
            ('date_order', '<', '{}-01-01 05:00:00'.format(int(self.ano_final_id.name) + 1)),
        ])
        partner_ids = sale_ids.partner_id
        product_ids = sale_ids.order_line.product_id
        num = 0

        for product_id in product_ids:
            for partner_id in partner_ids:
                data_x_ano = {}
                total = 0
                for ano in anos:
                    data_x_ano[ano] = {}
                    for x in range(1, 13):
                        if x == 12:
                            mes_final = 1
                            ano_final = ano + 1
                        else:
                            mes_final = x + 1
                            ano_final = ano
                        fch_inicial = datetime.strptime('{0}-{1:02d}-01 05:00:00'.format(ano, x), '%Y-%m-%d %H:%M:%S')
                        fch_final = datetime.strptime('{0}-{1:02d}-01 05:00:00'.format(ano_final, mes_final), '%Y-%m-%d %H:%M:%S')

                        line_ids = sale_ids.filtered(lambda x:
                            x.partner_id == partner_id and
                            fch_inicial <= x.date_order < fch_final
                        ).order_line.filtered(lambda x: x.product_id == product_id)
                        total += sum(line_ids.mapped('price_subtotal'))
                        data_x_ano[ano][x] = {
                            'total': sum(line_ids.mapped('price_subtotal')),
                            'qty': sum(line_ids.mapped('product_uom_qty')),
                        }
                if total > 0:
                    ws.write(6 + num, 0, product_id.name)
                    ws.write(6 + num, 1, product_id.marca_id.name if product_id.marca_id else '')
                    ws.write(6 + num, 2, product_id.familia_id.name if product_id.familia_id else '')
                    ws.write(6 + num, 3, product_id.sub_familia_id.name if product_id.sub_familia_id else '')
                    ws.write(6 + num, 4, product_id.categ_id.name if product_id.categ_id else '')
                    ws.write(6 + num, 5, partner_id.name)
                    for correlativo, ano in enumerate(anos):
                        for mes in range(1, 13):
                            ws.write(6 + num, 4 + 24*(correlativo) + 2*mes, data_x_ano[ano][mes]['qty'])
                            ws.write(6 + num, 5 + 24*(correlativo) + 2*mes, data_x_ano[ano][mes]['total'])
                    num += 1

        ws.set_column('A:F', 30)
        ws.set_column('G:ZZ', 11)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Comparativo_Historico_{0}_{1}'.format(self.ano_inicial_id.name, self.ano_final_id.name))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.comparativo.historico'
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

    # Funcion que convierte un número en la letra correspondiente a la columna en Excel
    # Ej. 2 --> "B"
    def num2col(self, n):
        string = ""
        while n > 0:
            n, remainder = divmod(n - 1, 26)
            string = chr(65 + remainder) + string
        return string
