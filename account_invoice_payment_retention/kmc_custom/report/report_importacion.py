# -*- coding: utf-8 -*-

from odoo import models


class OrdenImportacionXlsx(models.AbstractModel):
    _name = 'report.orden_importacion_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, record):
        for obj in record:
            sheet = workbook.add_worksheet(obj.name)
            sheet.write(0, 0, 'Purchase Orders')

            sheet.write(2, 0, 'PRODUCTO')
            sheet.write(2, 1, 'CANTIDAD')
            sheet.write(2, 2, 'PRECIO UNIT.')
            sheet.write(2, 3, 'TOTAL LAYERS')
            sheet.write(2, 4, 'TOTAL PALLETS')
            sheet.write(2, 5, 'TOTAL CUBICAJE')
            sheet.write(2, 6, 'TOTAL PESO')
            sheet.write(2, 7, 'TOTAL MONTO')

            cantidad = 0
            precio_unitario = 0
            total_layers = 0
            total_pallets = 0
            total_cubicaje = 0
            total_peso = 0
            total_monto = 0
            num = 0

            for num, line in enumerate(obj.orden_compra_ids):
                sheet.write(3 + num, 0, line.product_id.name)
                sheet.write(3 + num, 1, line.cantidad)
                sheet.write(3 + num, 2, line.precio_unitario)
                sheet.write(3 + num, 3, line.total_layers)
                sheet.write(3 + num, 4, line.total_pallets)
                sheet.write(3 + num, 5, line.total_cubicaje)
                sheet.write(3 + num, 6, line.total_peso)
                sheet.write(3 + num, 7, line.total_monto)

                cantidad += line.cantidad
                precio_unitario += line.precio_unitario
                total_layers += line.total_layers
                total_pallets += line.total_pallets
                total_cubicaje += line.total_cubicaje
                total_peso += line.total_peso
                total_monto += line.total_monto

            sheet.write(4 + num, 0, 'TOTAL')
            sheet.write(4 + num, 1, cantidad)
            sheet.write(4 + num, 2, precio_unitario)
            sheet.write(4 + num, 3, total_layers)
            sheet.write(4 + num, 4, total_pallets)
            sheet.write(4 + num, 5, total_cubicaje)
            sheet.write(4 + num, 6, total_peso)
            sheet.write(4 + num, 7, total_monto)

            sheet.set_column('A:A', 50)
            sheet.set_column('B:H', 15)