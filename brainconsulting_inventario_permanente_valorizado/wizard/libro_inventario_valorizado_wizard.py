# -*- coding: utf-8 -*-
import io
import base64
import xlsxwriter
from datetime import datetime, time
from odoo import models, fields, api, _
from odoo.exceptions import UserError


TABLA_12_Y_10 = {
    'outgoing1': ('01', '01'),  # Despacho con cita → Venta
    'outgoing2': ('01', '01'),  # Despacho sin cita → Venta
    'outgoing3': ('12', '01'),  # Muestra
    'outgoing4': ('08', '01'),  # Bonificación
    'outgoing5': ('09', '01'),  # Donación
    'outgoing6': ('13', ''),    # Merma
    'outgoing7': ('05', ''),    # Devolución - mal estado
    'outgoing8': ('05', ''),    # Devolución - error digitación
    'outgoing9': ('05', ''),    # Devolución - caja con productos mezclados
    'incoming1': ('02', '01'),  # Ingreso por compra
    'incoming2': ('05', ''),    # Ingreso por devolución
    'internal1': ('12', ''),    # Muestra interna
    'internal2': ('08', ''),    # Bonificación interna
    'internal3': ('09', ''),    # Donación interna
    'internal4': ('13', ''),    # Consumo interno
    'internal5': ('11', ''),    # Transferencia entre almacenes
}

class LibroInventarioValorizadoWizard(models.TransientModel):
    _name = 'libro.inventario.valorizado.wizard'
    _description = 'Libro Inventario Valorizado - Formato SUNAT 13.1'

    fecha_inicio = fields.Date('Fecha de inicio', required=True)
    fecha_fin = fields.Date('Fecha de fin', required=True)
    archivo_excel = fields.Binary('Archivo Excel')
    nombre_archivo = fields.Char('Nombre del archivo')

    def generar_excel(self):
        if self.fecha_inicio > self.fecha_fin:
            raise UserError('La fecha de inicio no puede ser mayor que la fecha de fin.')

        company = self.env.company
        periodo = self.fecha_inicio.strftime('%m/%Y')

        valuaciones = self.env['stock.valuation.layer'].search([
            ('create_date', '>=', datetime.combine(self.fecha_inicio, time.min)),
            ('create_date', '<=', datetime.combine(self.fecha_fin, time.max)),
            ('product_id.type', '=', 'product'),
        ], order='create_date')

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet("Formato 13.1")

        bold = workbook.add_format({'bold': True})
        center = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        border_center = workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})
        border = workbook.add_format({'border': 1})
        date_format = workbook.add_format({'border': 1, 'num_format': 'dd/mm/yyyy'})
        number_format = workbook.add_format({'border': 1, 'num_format': '#,##0.00'})

        # === ENCABEZADO SUNAT ===
        sheet.merge_range('A1:O1', 'FORMATO 13.1: "REGISTRO DE INVENTARIO PERMANENTE VALORIZADO - DETALLE DEL INVENTARIO VALORIZADO"', title_format)
        sheet.write('A3', 'PERIODO:')
        sheet.write('B3', periodo)
        sheet.write('A4', 'RUC:')
        sheet.write('B4', company.vat or '')
        sheet.write('A5', 'APELLIDOS Y NOMBRES, DENOMINACIÓN O RAZÓN SOCIAL:')
        sheet.write('B5', company.name or '')
        sheet.write('A6', 'ESTABLECIMIENTO (1):')
        sheet.write('A7', 'CÓDIGO DE LA EXISTENCIA:')
        sheet.write('A8', 'TIPO (TABLA 5):')
        sheet.write('A9', 'DESCRIPCIÓN:')
        sheet.write('A10', 'CÓDIGO DE LA UNIDAD DE MEDIDA (TABLA 6):')
        sheet.write('A11', 'MÉTODO DE VALUACIÓN:')

        # === CABECERA DE TABLA ===
        sheet.merge_range('A14:D14', 'DOCUMENTO DE TRASLADO, COMPROBANTE DE PAGO O DOCUMENTO INTERNO O SIMILAR', border_center)
        sheet.merge_range('E14:E15', 'TIPO DE OPERACIÓN (TABLA 12)', border_center)
        sheet.merge_range('F14:H14', 'ENTRADAS', border_center)
        sheet.merge_range('I14:K14', 'SALIDAS', border_center)
        sheet.merge_range('L14:N14', 'SALDO FINAL', border_center)

        headers = [
            'FECHA', 'TIPO (TABLA 10)', 'SERIE', 'NÚMERO',
            'TIPO OPERACIÓN', 'CANTIDAD', 'COSTO UNITARIO', 'COSTO TOTAL',
            'CANTIDAD', 'COSTO UNITARIO', 'COSTO TOTAL',
            'CANTIDAD', 'COSTO UNITARIO', 'COSTO TOTAL'
        ]
        for col, header in enumerate(headers):
            sheet.write(15, col, header, border_center)

        # === CONTENIDO ===
        row = 16
        saldos = {}

        for val in valuaciones:
            product = val.product_id
            qty = val.quantity
            unit_cost = val.unit_cost
            total_cost = qty * unit_cost


            move = val.stock_move_id

            # Acumular saldo
            saldos[product.id] = {
                'qty': saldos.get(product.id, {}).get('qty', 0.0) + qty,
                'val': saldos.get(product.id, {}).get('val', 0.0) + total_cost
            }

            # Datos comunes
            fecha = val.create_date.date()
            tipo_doc = ''
            serie = ''
            numero = ''

            if move:
                # VENTAS
                if move.sale_line_id and move.sale_line_id.invoice_lines:
                    factura = move.sale_line_id.invoice_lines[0].move_id
                    if factura:
                        tipo_doc = factura.l10n_latam_document_type_id.code or ''
                        ref = factura.name
                        if ref:
                            if '-' in ref:
                                serie, numero = ref.split('-', 1)
                            else:
                                serie = ref
                                numero = ''
                # COMPRAS
                elif move.purchase_line_id and move.purchase_line_id.invoice_lines:
                    factura = move.purchase_line_id.invoice_lines[0].move_id
                    if factura:
                        tipo_doc = factura.l10n_latam_document_type_id.code or ''
                        ref = factura.ref
                        if ref:
                            if '-' in ref:
                                serie, numero = ref.split('-', 1)
                            else:
                                serie = ref
                                numero = ''
            picking = move.picking_id if move else None
            tipo_operacion = ''
            tipo_doc_sunat = ''

            if picking:
                if picking.outgoing:
                    tipo_operacion, tipo_doc_sunat = TABLA_12_Y_10.get(picking.outgoing, ('01', '01'))
                elif picking.incoming:
                    tipo_operacion, tipo_doc_sunat = TABLA_12_Y_10.get(picking.incoming, ('02', '01'))
                elif picking.internal:
                    tipo_operacion, tipo_doc_sunat = TABLA_12_Y_10.get(picking.internal, ('11', ''))
                else:
                    # Si el tipo personalizado está vacío, usamos el tipo por defecto según picking_type_id.code
                    if picking.picking_type_id.code == 'outgoing':
                        tipo_operacion = '01'
                        tipo_doc_sunat = '01'
                    elif picking.picking_type_id.code == 'incoming':
                        tipo_operacion = '02'
                        tipo_doc_sunat = '01'
                    elif picking.picking_type_id.code == 'internal':
                        tipo_operacion = '11'
                        tipo_doc_sunat = ''

            # Si no se obtuvo tipo_doc desde factura, usar el sugerido por tipo de operación
            if not tipo_doc and tipo_doc_sunat:
                tipo_doc = tipo_doc_sunat

            entrada_qty = qty if qty > 0 else ''
            entrada_cost = unit_cost if qty > 0 else ''
            entrada_total = total_cost if qty > 0 else ''

            salida_qty = abs(qty) if qty < 0 else ''
            salida_cost = unit_cost if qty < 0 else ''
            salida_total = abs(total_cost) if qty < 0 else ''

            saldo_qty = saldos[product.id]['qty']
            saldo_val = saldos[product.id]['val']
            saldo_unit = saldo_val / saldo_qty if saldo_qty else 0.0

            # Escribir fila
            sheet.write(row, 0, fecha, date_format)
            sheet.write(row, 1, tipo_doc, border_center)
            sheet.write(row, 2, serie, border_center)
            sheet.write(row, 3, numero, border_center)
            sheet.write(row, 4, tipo_operacion, border_center)
            sheet.write(row, 5, entrada_qty, number_format)
            sheet.write(row, 6, entrada_cost, number_format)
            sheet.write(row, 7, entrada_total, number_format)
            sheet.write(row, 8, salida_qty, number_format)
            sheet.write(row, 9, salida_cost, number_format)
            sheet.write(row, 10, salida_total, number_format)
            sheet.write(row, 11, saldo_qty, number_format)
            sheet.write(row, 12, saldo_unit, number_format)
            sheet.write(row, 13, saldo_val, number_format)

            row += 1

        # Ajustar columnas
        sheet.set_column('A:N', 15)
        workbook.close()

        output.seek(0)
        archivo = output.read()
        nombre = f'Libro_Inv_Valorizado_{self.fecha_inicio.strftime("%Y%m%d")}_{self.fecha_fin.strftime("%Y%m%d")}.xlsx'

        self.write({
            'archivo_excel': base64.b64encode(archivo),
            'nombre_archivo': nombre,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/?model={self._name}&id={self.id}&field=archivo_excel&filename_field=nombre_archivo&download=true&filename={nombre}',
            'target': 'new',
        }
