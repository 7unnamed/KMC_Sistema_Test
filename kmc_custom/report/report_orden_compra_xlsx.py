# -*- coding: utf-8 -*-

import math

from odoo import models


class OrdenCompraXlsx(models.AbstractModel):
    _name = 'report.orden_compra_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, record):
        for obj in record:
            sheet = workbook.add_worksheet(obj.name)
            sheet.write(0, 0, 'Orden de compra')

            sheet.write(2, 0, 'PRODUCTO')
            sheet.write(2, 1, 'CÓD. EAN13')
            sheet.write(2, 2, 'CÓD. PROVEEDOR')
            sheet.write(2, 3, 'CANTIDAD DE CAJAS')
            sheet.write(2, 4, 'CANTIDAD')
            sheet.write(2, 5, 'PRECIO UNIT.')
            sheet.write(2, 6, 'SUBTOTAL')

            total = 0
            num = 0

            for num, line in enumerate(obj.order_line):
                ctd_cajas = 0
                if line.product_id.case:
                    ctd_cajas = self.my_round(line.product_qty / line.product_id.case, 2)
                sheet.write(3 + num, 0, line.product_id.name)
                sheet.write(3 + num, 1, line.ean13)
                sheet.write(3 + num, 2, line.cod_proveedor)
                sheet.write(3 + num, 3, ctd_cajas)
                sheet.write(3 + num, 4, line.product_qty)
                sheet.write(3 + num, 5, line.price_unit)
                sheet.write(3 + num, 6, line.price_subtotal)
                total += line.price_subtotal

            sheet.write(4 + num, 6, total)

            sheet.set_column('A:A', 30)
            sheet.set_column('B:G', 20)

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)