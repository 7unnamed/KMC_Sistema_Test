# # -*- coding: utf-8 -*-
#
# import io
# import xlsxwriter
# import base64
#
# from datetime import datetime, timedelta
#
# from odoo import api, models, fields
# from odoo.exceptions import UserError
#
#
# class ProyeccionCuentaPagarSoles(models.TransientModel):
#     _name = "proyeccion.cuenta.pagar.soles"
#
#     def action_generar_reporte(self):
#         output = io.BytesIO()
#         wb = xlsxwriter.Workbook(output, {'in_memory': True})
#         ws = wb.add_worksheet('Reporte')
#
#         titulo_style = wb.add_format({
#             'font_name': 'Calibri',
#             'font_size': 18,
#             'bold': True,
#         })
#
#         cabecera_style = wb.add_format({
#             'bold': True,
#             'font_size': 13,
#             'align': 'center',
#             'border': 1,
#         })
#
#         data_style = wb.add_format({
#             'border': 1,
#         })
#
#         data_final_style = wb.add_format({
#             'top': 1,
#             'bottom': 6,
#         })
#
#         fecha_actual = datetime.now() - timedelta(hours=5)
#         dia_semana_actual = fecha_actual.weekday()
#         diferencia_dias = (4 - dia_semana_actual) % 7
#         fechas_viernes = []
#
#         for _ in range(3):
#             fecha_siguiente_viernes = fecha_actual + timedelta(days=diferencia_dias)
#             fechas_viernes.append(fecha_siguiente_viernes.date())
#             diferencia_dias += 7
#
#         fecha_viernes_pasado = fechas_viernes[0] - timedelta(days=7)
#
#         # diferencia_dias = (dia_semana_actual - 4) % 7
#         # fecha_viernes_pasado = (fecha_actual - timedelta(days=diferencia_dias)).date()
#
#         ws.write(0, 0, 'Proyección cuenta por pagar en soles', titulo_style)
#         ws.write(2, 0, 'Concepto', cabecera_style)
#         ws.write(2, 1, 'Crédito', cabecera_style)
#         ws.write(2, 2, 'Cliente', cabecera_style)
#         ws.write(2, 3, '{0}'.format(fechas_viernes[0].strftime("%d-%m-%Y")), cabecera_style)
#         ws.write(2, 4, '{0}'.format(fechas_viernes[1].strftime("%d-%m-%Y")), cabecera_style)
#         ws.write(2, 5, '{0}'.format(fechas_viernes[2].strftime("%d-%m-%Y")), cabecera_style)
#         ws.write(2, 6, 'Total', cabecera_style)
#
#         move_ids = self.env['account.move'].search([
#             ('state', '=', 'posted'),
#             ('move_type', '=', 'in_invoice'),
#             ('currency_id', '=', self.env.ref('base.PEN').id),
#             ('amount_residual', '>', 0),
#             ('invoice_date_due', '<=', fechas_viernes[2]),
#             # ('invoice_date_due', '>=', fecha_viernes_pasado),
#             ('tipo_documento_compra', '!=', self.env.ref('l10n_pe_edi_catalog_new.l10n_pe_edi_cat01_02').id),
#         ])
#
#         partner_ids = move_ids.mapped('partner_id')
#         plazo_pago = []
#         total = [0, 0, 0]
#         conceptos = []
#         num = 0
#         for num, partner_id in enumerate(partner_ids):
#             subtotal = []
#             move_filtrada_ids = move_ids.filtered(
#                 lambda x: x.partner_id == partner_id
#             )
#             for x in range(0, 3):
#                 if x == 0:
#                     move_sem_ids = move_filtrada_ids.filtered(
#                         lambda x: x.invoice_date_due <= fechas_viernes[0]
#                     )
#                 elif x == 1:
#                     move_sem_ids = move_filtrada_ids.filtered(
#                         lambda x: x.invoice_date_due >= fechas_viernes[0] and
#                                   x.invoice_date_due <= fechas_viernes[1]
#                     )
#                 else:
#                     move_sem_ids = move_filtrada_ids.filtered(
#                         lambda x: x.invoice_date_due >= fechas_viernes[1] and
#                                   x.invoice_date_due <= fechas_viernes[2]
#                     )
#
#                 subtotal.append(sum(move_sem_ids.mapped('amount_residual')))
#                 for record in move_sem_ids:
#                     if record.invoice_payment_term_id:
#                         plazo_pago.append(record.invoice_payment_term_id.name)
#                     if record.concepto:
#                         conceptos.append(record.concepto)
#
#             plazo = list(set(plazo_pago))
#             concepto = list(set(conceptos))
#             ws.write(3 + num, 0, concepto[0] if concepto else '', data_style)
#             ws.write(3 + num, 1, plazo[0] if plazo else '', data_style)
#             ws.write(3 + num, 2, partner_id.name, data_style)
#             ws.write(3 + num, 3, subtotal[0], data_style)
#             ws.write(3 + num, 4, subtotal[1], data_style)
#             ws.write(3 + num, 5, subtotal[2], data_style)
#             ws.write(3 + num, 6, sum(subtotal), data_style)
#
#             total[0] += subtotal[0]
#             total[1] += subtotal[1]
#             total[2] += subtotal[2]
#
#         if total:
#             ws.write(5 + num, 3, total[0], data_final_style)
#             ws.write(5 + num, 4, total[1], data_final_style)
#             ws.write(5 + num, 5, total[2], data_final_style)
#             ws.write(5 + num, 6, sum(total), data_final_style)
#
#         ws.set_column('A:G', 20)
#         ws.set_column('C:C', 30)
#         wb.close()
#         output.seek(0)
#         data = output.read()
#
#         if data:
#             temporal_id = self.env['archivo.temporal'].create({
#                 'filecontent': base64.b64encode(data),
#             })
#             filename_field = 'Proyección cuentas por pagar soles al {0}'.format(fechas_viernes[0].strftime("%d-%m-%Y"))
#
#             if temporal_id:
#                 return {
#                     'res_model': 'ir.actions.act_url',
#                     'type': 'ir.actions.act_url',
#                     'target': 'new',
#                     'url': (
#                         'web/content/?model=archivo.temporal'
#                         '&id={0}'
#                         '&filename_field={1}'
#                         '&field=filecontent'
#                         '&download=true'
#                         '&filename={1}.xlsx'.format(
#                             temporal_id.id,
#                             filename_field
#                         )
#                     ),
#                 }
#             else:
#                 raise UserError('Hubo un error en la descarga')

from datetime import datetime, timedelta
import io
import xlsxwriter
import base64
from odoo import api, models, fields
from odoo.exceptions import UserError

class ProyeccionCuentaPagarSoles(models.TransientModel):
    _name = "proyeccion.cuenta.pagar.soles"

    def action_generar_reporte(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({'font_name': 'Calibri', 'font_size': 18, 'bold': True})
        cabecera_style = wb.add_format({'bold': True, 'font_size': 13, 'align': 'center', 'border': 1})
        data_style = wb.add_format({'border': 1})
        data_final_style = wb.add_format({'top': 1, 'bottom': 6})

        fecha_actual = datetime.now() - timedelta(hours=5)
        dia_semana_actual = fecha_actual.weekday()

        diferencia_dias = (4 - dia_semana_actual) % 7
        fechas_viernes = []
        for _ in range(3):
            fecha_siguiente_viernes = fecha_actual + timedelta(days=diferencia_dias)
            fechas_viernes.append(fecha_siguiente_viernes.date())
            diferencia_dias += 7

        fecha_viernes_pasado = fechas_viernes[0] - timedelta(days=7)

        ws.write(0, 0, 'Proyección cuenta por pagar en soles', titulo_style)
        ws.write(2, 0, 'Concepto', cabecera_style)
        ws.write(2, 1, 'Crédito', cabecera_style)
        ws.write(2, 2, 'Cliente', cabecera_style)
        ws.write(2, 3, fechas_viernes[0].strftime("%d-%m-%Y"), cabecera_style)
        ws.write(2, 4, fechas_viernes[1].strftime("%d-%m-%Y"), cabecera_style)
        ws.write(2, 5, fechas_viernes[2].strftime("%d-%m-%Y"), cabecera_style)
        ws.write(2, 6, 'Total', cabecera_style)

        move_ids = self.env['account.move'].search([
            ('state', '=', 'posted'),
            ('move_type', '=', 'in_invoice'),
            ('currency_id', '=', self.env.ref('base.PEN').id),
            ('amount_residual', '>', 0),
            ('invoice_date_due', '<=', fechas_viernes[2]),
            ('tipo_documento_compra', '!=', self.env.ref('l10n_pe_edi_catalog_new.l10n_pe_edi_cat01_02').id),
        ])

        partner_ids = move_ids.mapped('partner_id')
        total = [0, 0, 0]
        num = 0

        for partner_id in partner_ids:
            subtotal = [0, 0, 0]
            move_filtrada_ids = move_ids.filtered(lambda x: x.partner_id == partner_id)

            for i in range(3):
                inicio_semana = fechas_viernes[i - 1] if i > 0 else fecha_viernes_pasado
                fin_semana = fechas_viernes[i]

                move_sem_ids = move_filtrada_ids.filtered(lambda x: inicio_semana < x.invoice_date_due <= fin_semana)
                subtotal[i] = sum(move_sem_ids.mapped('amount_residual'))

            ws.write(3 + num, 0, partner_id.name, data_style)
            ws.write(3 + num, 3, subtotal[0], data_style)
            ws.write(3 + num, 4, subtotal[1], data_style)
            ws.write(3 + num, 5, subtotal[2], data_style)
            ws.write(3 + num, 6, sum(subtotal), data_style)

            total[0] += subtotal[0]
            total[1] += subtotal[1]
            total[2] += subtotal[2]
            num += 1

        if total:
            ws.write(3 + num, 3, total[0], data_final_style)
            ws.write(3 + num, 4, total[1], data_final_style)
            ws.write(3 + num, 5, total[2], data_final_style)
            ws.write(3 + num, 6, sum(total), data_final_style)

        ws.set_column('A:G', 20)
        ws.set_column('C:C', 30)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Proyección cuentas por pagar soles al {0}'.format(fechas_viernes[0].strftime("%d-%m-%Y"))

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

