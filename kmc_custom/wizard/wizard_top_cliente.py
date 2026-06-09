# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardTopCliente(models.TransientModel):
    _name = "wizard.top.cliente"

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
    ctd = fields.Integer(
        string='Cantidad TOP',
        default=20,
    )
    filecontent = fields.Binary(string='Archivo')

    def generar_reporte(self):
        if self.ctd <= 0:
            raise UserError('La cantidad TOP debe ser mayor a 0.')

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

        ws.write(0, 0, 'TOP Clientes', titulo_style)
        ws.write(2, 0, 'Año: {0}'.format(self.ano_id.name), titulo_style)

        ws.write(4, 0, 'Nº', cabecera_style)
        ws.write(4, 1, 'Nombre', cabecera_style)
        ws.write(4, 2, 'S/', cabecera_style)
        ws.write(4, 3, '%', cabecera_style)

        query = '''
            select so.partner_id, rp.name, sum(so.amount_total) as total
            from sale_order so
            inner join res_partner rp on rp.id = so.partner_id
            where so.state in ('sale', 'done') and
                  so.date_order >= %(inicio)s and
                  so.date_order < %(fin)s
            group by so.partner_id, rp.name
            order by total desc
        '''

        self._cr.execute(query, {
            'inicio': datetime.strptime('{0}-01-01 05:00:00'.format(self.ano_id.name), '%Y-%m-%d %H:%M:%S'),
            'fin': datetime.strptime('{0}-01-01 05:00:00'.format(int(self.ano_id.name) + 1), '%Y-%m-%d %H:%M:%S'),
        })

        resultado = self._cr.fetchall()

        total = sum(tupla[2] for tupla in resultado)
        tot_otros = 0
        ctd_cliente = 0
        for num, record in enumerate(resultado):
            if num + 1 <= self.ctd:
                ws.write(5 + num, 0, '{0}'.format(num + 1), data_style)
                ws.write(5 + num, 1, record[1], data_style)
                ws.write(5 + num, 2, record[2], data_number_style)
                ws.write(5 + num, 3, record[2] * 100 / total, data_number_style)
                ctd_cliente += 1
            else:
                tot_otros += record[2]

        if total:
            ws.write(5 + ctd_cliente, 0, '{0}'.format(ctd_cliente + 1), data_style)
            ws.write(5 + ctd_cliente, 1, 'Otros', data_style)
            ws.write(5 + ctd_cliente, 2, tot_otros, data_number_style)
            ws.write(5 + ctd_cliente, 3, tot_otros * 100 / total, data_number_style)

        ws.write(6 + ctd_cliente, 1, 'Total', total_style)
        ws.write(6 + ctd_cliente, 2, total, total_number_style)
        ws.write(6 + ctd_cliente, 3, 100, total_number_style)

        ws.set_column('B:B', 50)
        ws.set_column('C:C', 10)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('TOP_clientes_{0}'.format(self.ano_id.name))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.top.cliente'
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
