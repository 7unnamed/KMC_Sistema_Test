from odoo import models
import xlsxwriter
import io
from datetime import datetime

class KiwaReport(models.AbstractModel):
    _name = 'report.report_kiwa.kiwa_xlsx_report'
    _description = 'Kiwa Excel Report'

    def generate_xlsx_report(self, data, records):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Reporte Kiwa')

        # Formato de encabezado
        header_format = workbook.add_format({'bold': True, 'bg_color': '#D3D3D3'})

        # Encabezados de la tabla
        headers = [
            'Referencia del pedido', 'Facturas', 'Producto', 'Lote', 'Guias', 'Fecha de pedido',
            'Cliente', 'Marca', 'Cantidad facturada', 'Importe facturado sin IGV',
            'Cantidad', 'Precio unitario', 'Subtotal'
        ]
        for col, header in enumerate(headers):
            sheet.write(0, col, header, header_format)

        row = 1
        for order in records:
            # Verificar si hay productos AMA TIME en las líneas de picking
            contains_ama_time = any(
                move_line.product_id.marca_id.name == 'AMA TIME'
                for picking in order.picking_ids
                for move in picking.move_ids_without_package
                for move_line in move.move_line_ids
            )

            if not contains_ama_time:
                continue  # Saltar este pedido si no hay productos AMA TIME

            picking_names = ', '.join(
                str(name) for name in order.picking_ids.mapped('l10n_pe_edi_picking_name') if name
            ) if order.picking_ids else ''

            for line in order.order_line:
                if line.product_id.marca_id.name != 'AMA TIME':
                    continue

                # Lotes asociados
                lots_names = ', '.join(
                    str(move_line.lot_id.name) for picking in order.picking_ids.filtered(lambda p: p.state not in ['cancel', 'draft'])
                    for move in picking.move_ids_without_package
                    for move_line in move.move_line_ids
                    if move_line.lot_id and move_line.product_id == line.product_id
                ) if order.picking_ids else ''

                # Facturas relacionadas con el producto AMA TIME
                invoice_names = ', '.join(
                    inv.name for inv in order.invoice_ids.filtered(lambda p: p.state not in ['cancel', 'draft'])
                    if any(
                        inv_line.product_id.id == line.product_id.id and
                        inv_line.product_id.marca_id.name == 'AMA TIME'
                        for inv_line in inv.invoice_line_ids
                    )
                ) if order.invoice_ids else ''

                if not invoice_names:
                    continue  # Si la línea no tiene factura con AMA TIME, no incluir

                sheet.write(row, 0, order.name or '')  # Referencia del pedido
                sheet.write(row, 1, invoice_names)  # Facturas AMA TIME
                sheet.write(row, 2, line.product_id.name or '')  # Producto
                sheet.write(row, 3, lots_names)  # Lotes
                sheet.write(row, 4, picking_names)  # Guías
                sheet.write(row, 5, str(order.date_order) or '')  # Fecha
                sheet.write(row, 6, order.partner_id.name or '')  # Cliente
                sheet.write(row, 7, line.product_id.marca_id.name or '')  # Marca
                sheet.write(row, 8, line.qty_invoiced or 0)  # Cant. facturada
                sheet.write(row, 9, line.price_subtotal or 0)  # Importe sin IGV
                sheet.write(row, 10, line.product_uom_qty or 0)  # Cantidad
                sheet.write(row, 11, line.price_unit or 0)  # Precio unitario
                sheet.write(row, 12, line.price_subtotal or 0)  # Subtotal
                row += 1

        workbook.close()
        output.seek(0)
        return output.getvalue()