from odoo import models
from odoo.http import content_disposition, request


class RegistrosVentas(models.AbstractModel):
    _name = 'report.registro_venta_14_1_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = "Registro de Venta 14.1"

    def generate_xlsx_report(self, workbook, data, registros_ventas):
            

            sheet = workbook.add_worksheet('Registro Ventas')
            FORMAT_TITLE = workbook.add_format({'font_size': 12,'bold': True,'align': 'center', 'bg_color': '#D9D9D9'})
            FORMAT_HEAD = workbook.add_format({'font_size': 12,'border': 1,'bold': True,'align': 'center','color': '#FFFFFF', 'bg_color': '#3A3846'})
            FORMAT_DATE = workbook.add_format({'num_format': 'dd/mm/yy'})
            row = 1
            col = 1
            
            sheet.merge_range(row, col, row, col + 29, 'FORMATO 8.1: "FORMATO DE LLENADO DEL PDT 621" (*)', FORMAT_TITLE)
            row += 1
            sheet.merge_range(row, col, row + 2, col + 2 , 'MOSEL SAC')
            row += 3
            sheet.merge_range(row, col, row + 3, col , 'NÚMERO CORRELATIVO DEL REGISTRO O CÓDIGO UNICO DE LA OPERACIÓN',FORMAT_HEAD)
            col += 1
            sheet.merge_range(row, col, row + 3, col , 'FECHA DE EMISIÓN DEL COMPROBANTE DE PAGO O DOCUMENTO',FORMAT_HEAD)
            col += 1
            sheet.merge_range(row, col, row + 3, col , 'FECHA DE VENCIMIENTO O FECHA DE PAGO (1)',FORMAT_HEAD)
            col += 1
            sheet.merge_range(row, col, row + 1 , col + 2 , 'COMPROBANTE DE PAGO O DOCUMENTO',FORMAT_HEAD)
            row += 2
            sheet.merge_range(row, col, row + 1, col , 'TIPO (TABLA 10)',FORMAT_HEAD)
            col += 1
            sheet.merge_range(row, col, row + 1, col , 'SERIE O CÓDIGO DE LA DEPENDENCIA ADUANERA (TABLA 11)',FORMAT_HEAD)
            col += 1
            sheet.merge_range(row, col, row + 1, col , 'AÑO DE EMISIÓN DE LA DUA O DSI',FORMAT_HEAD)
            col += 1
            row = 5
            sheet.merge_range(row, col, row + 3, col , 'N° DEL COMPROBANTE DE PAGO ',FORMAT_HEAD)
            col += 1
            sheet.merge_range(row, col, row , col + 3 , 'INFORMACION DEL PROVEEDOR',FORMAT_HEAD)

            row += 4
            col = 1
            vals = []
            for i in registros_ventas:

                vals.append({
                      'numero_correlativo': i.numero_correlativo,      
                      'fecha_emision': i.fecha_emision

                        })
            for val in vals:
                sheet.write(row, col    , val['numero_correlativo'])
                sheet.write(row, col + 1, val['fecha_emision'], FORMAT_DATE)
                row += 1