# -*- coding: utf-8 -*-
import io
import xlsxwriter
import base64
from datetime import datetime
from odoo import api, fields, models
from odoo.exceptions import UserError


class WizardAnalisisCuenta(models.TransientModel):
    _name = 'wizard.analisis.cuenta'

    MES = [
        ('1', 'ENERO'),
        ('2', 'FEBRERO'),
        ('3', 'MARZO'),
        ('4', 'ABRIL'),
        ('5', 'MAYO'),
        ('6', 'JUNIO'),
        ('7', 'JULIO'),
        ('8', 'AGOSTO'),
        ('9', 'SETIEMBRE'),
        ('10', 'OCTUBRE'),
        ('11', 'NOVIEMBRE'),
        ('12', 'DICIEMBRE'),
    ]
    tipo_cuenta = fields.Selection(selection=[
        ('todos', 'Todos'),
        ('seleccionar', 'Seleccionar'),
    ], string='Tipo cuenta', default='todos')
    cuenta_ids = fields.Many2many(
        comodel_name='account.account',
        string='Cuentas'
    )
    mes = fields.Selection(
        selection=MES,
        string="Mes"
    )
    ano = fields.Selection(
        selection=[(str(i), str(i)) for i in range(2020, datetime.now().year + 2)],
        string="Año"
    )

    def generar_reporte(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        wsp = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 12,
            'bold': True,
            'align': 'center',
        })
        cabecera_style = wb.add_format({
            'font_name': 'Calibri',
            'font_color': '#FFFFFF',
            'bg_color': '#394746',
            'bold': True,
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'border_color': '#FFFFFF',
        })
        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
            'border': 1,
        })
        data_style = wb.add_format({
            'border': 1,
            'num_format': '#,##0.00',
        })

        fch_actual = fields.Date.context_today(self)
        fch_actual_txt = f'{fch_actual.day}-{fch_actual.month}-{fch_actual.year}'
        wsp.merge_range('A1:Q1', self.env.company.name, titulo_style)
        wsp.merge_range('A2:Q2', 'DOCUMENTOS PENDIENTES', titulo_style)
        wsp.merge_range('A3:Q3', f'AL {fch_actual.day} DE {fch_actual.month} DEL {fch_actual.year}', titulo_style)

        # Cabecera de columnas
        headers = [
            'FECHA SALDO', 'CUENTA', 'ANEXO', 'DESCRIPCIÓN', 'TD', 'NÚMERO DOCUMENTO',
            'FECHA DOCUMENTO', 'FECHA VENCTO', 'FECHA COMPROB.', 'COMPROBANTE',
            'GLOSA', 'MO', 'DEBE US', 'HABER US', 'DEBE MN', 'HABER MN', 'TC'
        ]
        for idx, header in enumerate(headers):
            wsp.write(4, idx, header, cabecera_style)

        # Definición de dominio para filtrar apuntes contables
        domain = [('parent_state', '=', 'posted')]

        # Filtrar por cuenta si es necesario
        if self.tipo_cuenta == 'seleccionar' and self.cuenta_ids:
            domain.append(('account_id', 'in', self.cuenta_ids.ids))

        # Filtrar por mes y año en el campo `line.date`
        if self.mes and self.ano:
            start_date = datetime(int(self.ano), int(self.mes), 1)
            end_date = datetime(int(self.ano), int(self.mes) + 1, 1) if int(self.mes) < 12 else datetime(int(self.ano) + 1, 1, 1)
            domain.append(('date', '>=', start_date))
            domain.append(('date', '<', end_date))

        move_lines = self.env['account.move.line'].search(domain)

        contador = 0
        for line in move_lines:
            wsp.write(5 + contador, 0, line.date, fch_style)
            wsp.write(5 + contador, 1, line.account_id.code, data_style)
            wsp.write(5 + contador, 2, line.partner_id.name if line.partner_id else '', data_style)
            wsp.write(5 + contador, 3, line.name, data_style)
            wsp.write(5 + contador, 4, line.move_id.name[:4], data_style)
            wsp.write(5 + contador, 5, line.move_id.name, data_style)
            wsp.write(5 + contador, 6, line.move_id.invoice_date, fch_style)
            wsp.write(5 + contador, 7, line.move_id.invoice_date_due, fch_style)
            wsp.write(5 + contador, 8, line.move_id.date, fch_style)
            wsp.write(5 + contador, 9, line.move_id.ref, data_style)
            wsp.write(5 + contador, 10, line.name, data_style)
            wsp.write(5 + contador, 11, 'MN' if line.currency_id == self.env.ref('base.PEN') else 'US', data_style)
            wsp.write(5 + contador, 12, line.debit if line.currency_id == self.env.ref('base.USD') else '', data_style)
            wsp.write(5 + contador, 13, line.credit if line.currency_id == self.env.ref('base.USD') else '', data_style)
            wsp.write(5 + contador, 14, line.debit if line.currency_id == self.env.ref('base.PEN') else '', data_style)
            wsp.write(5 + contador, 15, line.credit if line.currency_id == self.env.ref('base.PEN') else '', data_style)
            wsp.write(5 + contador, 16, '', data_style)
            contador += 1

        wsp.set_column('A:B', 11)
        wsp.set_column('C:C', 30)
        wsp.set_column('D:D', 21)
        wsp.set_column('E:E', 8)
        wsp.set_column('F:F', 20)
        wsp.set_column('G:I', 13)
        wsp.set_column('J:J', 20)
        wsp.set_column('K:K', 80)
        wsp.set_column('L:L', 4)
        wsp.set_column('M:Q', 10)

        wsp.set_row(4, 35)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Analisis de cuentas {0}'.format(fch_actual_txt)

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