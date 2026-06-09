#
# from odoo import http
# from odoo.http import request
# import io
# import xlsxwriter
#
# class ProgramacionPagoReportController(http.Controller):
#
#     @http.route('/programacion_pago/programacion_excel', type='http', auth='user', csrf=False)
#     def generar_reporte_excel(self, ids=None):
#         if not ids:
#             return request.not_found()
#
#         ids = list(map(int, ids.split(',')))
#
#         output = io.BytesIO()
#         workbook = xlsxwriter.Workbook(output, {'in_memory': True})
#         worksheet = workbook.add_worksheet("Reporte Pagos")
#
#         worksheet.set_column('A:A', 20)  # N° de Factura
#         worksheet.set_column('B:B', 20)  # Fecha de emisión
#         worksheet.set_column('C:C', 20)  # Fecha de Vcto.
#         worksheet.set_column('D:D', 15)  # Importe S/
#         worksheet.set_column('E:E', 10)  # Moneda
#         worksheet.set_column('F:F', 20)  # Importe retención
#         worksheet.set_column('G:G', 40)  # Cuenta bancaria
#
#         title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
#         subtitle_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center'})
#         header_format = workbook.add_format(
#             {'bold': True, 'bg_color': '#D9E1F2', 'align': 'center', 'valign': 'vcenter'})
#         text_format = workbook.add_format({'align': 'left'})
#         currency_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right'})
#         total_format = workbook.add_format(
#             {'bold': True, 'bg_color': '#FCE4D6', 'num_format': '#,##0.00', 'align': 'right'})
#         group_title_format = workbook.add_format({'bold': True, 'bg_color': '#B4C6E7', 'align': 'left'})
#
#         worksheet.merge_range('A1:G1', "KMC INTERNATIONAL S.A.C", title_format)
#         worksheet.merge_range('A2:G2', "PROGRAMACIÓN DE PAGOS A PROVEEDORES", subtitle_format)
#         worksheet.merge_range('A3:G3', "XX DE NOVIEMBRE DEL 2024", subtitle_format)
#
#         row = 5
#
#         pagos = request.env['programacion.pago.cabecera'].browse(ids).sorted(
#             key=lambda r: r.razon_social or "")
#         proveedores = pagos.mapped('razon_social')
#
#         for proveedor in proveedores:
#             proveedor_pagos = pagos.filtered(lambda p: p.razon_social == proveedor)
#             worksheet.merge_range(row, 0, row, 6, f"RUC {proveedor_pagos[0].ruc} {proveedor}", group_title_format)
#             row += 1
#
#             headers = [
#                 "N° de Factura", "Fecha de emisión", "Fecha de Vcto.",
#                 "Importe S/", "Moneda", "Importe retención", "Cuenta bancaria"
#             ]
#             for col_num, header in enumerate(headers):
#                 worksheet.write(row, col_num, header, header_format)
#             row += 1
#
#             total_importe = 0.0
#             total_retencion = 0.0
#             for pago in proveedor_pagos:
#                 worksheet.write(row, 0, pago.nro_factura or '', text_format)
#                 worksheet.write(row, 1, pago.fecha_factura or '', text_format)
#                 worksheet.write(row, 2, pago.fecha_programada.strftime('%Y-%m-%d') if pago.fecha_programada else '',
#                                 text_format)
#                 worksheet.write(row, 3, pago.monto_a_pagar, currency_format)
#                 worksheet.write(row, 4, pago.tipo_moneda or '', text_format)
#                 worksheet.write(row, 5, pago.detraccion, currency_format)
#                 worksheet.write(row, 6, pago.acc_number or '', text_format)
#                 total_importe += pago.monto_a_pagar
#                 total_retencion += pago.detraccion
#                 row += 1
#
#             worksheet.write(row, 2, "IMPORTE TOTAL", header_format)
#             worksheet.write(row, 3, total_importe, total_format)
#             worksheet.write(row, 5, total_retencion, total_format)
#             row += 2
#
#         workbook.close()
#         output.seek(0)
#
#         return request.make_response(
#             output.getvalue(),
#             headers=[
#                 ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
#                 ('Content-Disposition', 'attachment; filename="Reporte_Pagos.xlsx"')
#             ]
#         )
#
#
#

from datetime import datetime
from odoo import http
from odoo.http import request
import io
import xlsxwriter

class ProgramacionPagoReportController(http.Controller):

    @http.route('/programacion_pago/programacion_excel', type='http', auth='user', csrf=False)
    def generar_reporte_excel(self, ids=None):
        if not ids:
            return request.not_found()

        ids = list(map(int, ids.split(',')))

        today = datetime.now()
        fecha_actual = today.strftime("%d DE %B DEL %Y").upper()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Reporte Pagos")

        worksheet.set_column('A:A', 20)  # N° de Factura
        worksheet.set_column('B:B', 20)  # Fecha de emisión
        worksheet.set_column('C:C', 20)  # Fecha de Vcto.
        worksheet.set_column('D:D', 15)  # Importe S/
        worksheet.set_column('E:E', 10)  # Moneda
        worksheet.set_column('F:F', 20)  # Importe retención
        worksheet.set_column('G:G', 40)  # Cuenta bancaria

        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
        subtitle_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center'})
        header_format = workbook.add_format(
            {'bold': True, 'bg_color': '#D9E1F2', 'align': 'center', 'valign': 'vcenter'})
        text_format = workbook.add_format({'align': 'left'})
        currency_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right'})
        total_format = workbook.add_format(
            {'bold': True, 'bg_color': '#FCE4D6', 'num_format': '#,##0.00', 'align': 'right'})
        group_title_format = workbook.add_format({'bold': True, 'bg_color': '#B4C6E7', 'align': 'left'})

        worksheet.merge_range('A1:G1', "KMC INTERNATIONAL S.A.C", title_format)
        worksheet.merge_range('A2:G2', "PROGRAMACIÓN DE PAGOS A PROVEEDORES", subtitle_format)
        worksheet.merge_range('A3:G3', fecha_actual, subtitle_format)

        row = 5

        pagos = request.env['programacion.pago.cabecera'].browse(ids).sorted(
            key=lambda r: r.razon_social or "")
        proveedores = list(set(pagos.mapped('razon_social')))

        for proveedor in proveedores:
            proveedor_pagos = pagos.filtered(lambda p: p.razon_social == proveedor)
            worksheet.merge_range(row, 0, row, 6, f"RUC {proveedor_pagos[0].ruc} {proveedor}", group_title_format)
            row += 1

            headers = [
                "N° de Factura", "Fecha de emisión", "Fecha de Vcto.",
                "Importe S/", "Moneda", "Importe retención", "Cuenta bancaria"
            ]
            for col_num, header in enumerate(headers):
                worksheet.write(row, col_num, header, header_format)
            row += 1

            total_importe = 0.0
            total_retencion = 0.0
            for pago in proveedor_pagos:
                worksheet.write(row, 0, pago.nro_factura or '', text_format)
                worksheet.write(row, 1, pago.fecha_factura or '', text_format)
                worksheet.write(row, 2, pago.fecha_programada.strftime('%Y-%m-%d') if pago.fecha_programada else '',
                                text_format)
                worksheet.write(row, 3, pago.monto_a_pagar, currency_format)
                worksheet.write(row, 4, pago.tipo_moneda or '', text_format)
                worksheet.write(row, 5, pago.detraccion, currency_format)
                worksheet.write(row, 6, pago.acc_number or '', text_format)
                total_importe += pago.monto_a_pagar
                total_retencion += pago.detraccion
                row += 1

            worksheet.write(row, 2, "IMPORTE TOTAL", header_format)
            worksheet.write(row, 3, total_importe, total_format)
            worksheet.write(row, 5, total_retencion, total_format)
            row += 2

        workbook.close()
        output.seek(0)

        return request.make_response(
            output.getvalue(),
            headers=[
                ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                ('Content-Disposition', f'attachment; filename="Reporte_Pagos_{today.strftime("%Y%m%d")}.xlsx"')
            ]
        )

