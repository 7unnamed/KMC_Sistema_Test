# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import datetime, timedelta

from odoo import api, models, fields
from odoo.exceptions import UserError


class ProyeccionCuentaCobrarSoles(models.TransientModel):
    _name = "proyeccion.cuenta.cobrar.soles"

    def action_generar_reporte(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        # Estilos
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
            'border': 1,
        })
        data_final_style = wb.add_format({
            'top': 1,
            'bottom': 6,
        })

        # Calcular próximos tres viernes
        fecha_actual = datetime.now() - timedelta(hours=5)
        dia_semana_actual = fecha_actual.weekday()
        diferencia_dias = (4 - dia_semana_actual) % 7
        fechas_viernes = []
        for _ in range(3):
            fecha_viernes = fecha_actual + timedelta(days=diferencia_dias)
            fechas_viernes.append(fecha_viernes.date())
            diferencia_dias += 7

        # Escribir encabezados
        ws.write(0, 0, 'Proyección cuenta por cobrar en soles', titulo_style)
        ws.write(2, 0, 'Nº', cabecera_style)
        ws.write(2, 1, 'Crédito', cabecera_style)
        ws.write(2, 2, 'Cliente', cabecera_style)
        for i, f in enumerate(fechas_viernes):
            ws.write(2, 3 + i, f.strftime("%d-%m-%Y"), cabecera_style)
        ws.write(2, 6, 'Total', cabecera_style)

        # Buscar facturas
        move_ids = self.env['account.move'].search([
            ('state', '=', 'posted'),
            ('move_type', '=', 'out_invoice'),
            ('currency_id', '=', self.env.ref('base.PEN').id),
            ('amount_residual', '>', 0),
            ('invoice_date_due', '<=', fechas_viernes[2]),
        ])
        # Si es CENCOSUD, filtra solo desde 01-01-2025
        move_ids = move_ids.filtered(lambda m: not m.partner_id.name.upper() == 'CENCOSUD RETAIL PERU S.A.' or (m.invoice_date and m.invoice_date >= fields.Date.from_string('2025-01-01')))
 
        partner_ids = move_ids.mapped('partner_id')
        total = [0, 0, 0]
        for num, partner_id in enumerate(partner_ids):
            subtotal = [0, 0, 0]

            move_partner_ids = move_ids.filtered(lambda x: x.partner_id == partner_id)

            # Primera semana: <= primer viernes
            move_sem1 = move_partner_ids.filtered(
                lambda x: x.invoice_date_due <= fechas_viernes[0]
            )
            subtotal[0] = sum(move_sem1.mapped('amount_residual'))

            # Segunda semana: sabado después del primer viernes hasta segundo viernes
            move_sem2 = move_partner_ids.filtered(
                lambda x: fechas_viernes[0] < x.invoice_date_due <= fechas_viernes[1]
            )
            subtotal[1] = sum(move_sem2.mapped('amount_residual'))

            # Tercera semana: sabado después del segundo viernes hasta tercer viernes
            move_sem3 = move_partner_ids.filtered(
                lambda x: fechas_viernes[1] < x.invoice_date_due <= fechas_viernes[2]
            )
            subtotal[2] = sum(move_sem3.mapped('amount_residual'))

            plazo_pago = list(set(move_partner_ids.mapped('invoice_payment_term_id.name')))
            ws.write(3 + num, 0, num + 1, data_style)
            ws.write(3 + num, 1, plazo_pago[0] if plazo_pago else '', data_style)
            ws.write(3 + num, 2, partner_id.name, data_style)
            ws.write(3 + num, 3, subtotal[0], data_style)
            ws.write(3 + num, 4, subtotal[1], data_style)
            ws.write(3 + num, 5, subtotal[2], data_style)
            ws.write(3 + num, 6, sum(subtotal), data_style)

            total[0] += subtotal[0]
            total[1] += subtotal[1]
            total[2] += subtotal[2]

        # Escribir totales
        if partner_ids:
            ws.write(4 + num, 3, total[0], data_final_style)
            ws.write(4 + num, 4, total[1], data_final_style)
            ws.write(4 + num, 5, total[2], data_final_style)
            ws.write(4 + num, 6, sum(total), data_final_style)

        ws.set_column('A:G', 20)
        ws.set_column('C:C', 30)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Proyección cuentas por cobrar al {0}'.format(fechas_viernes[0].strftime("%d-%m-%Y"))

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
