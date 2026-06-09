# -*- coding: utf-8 -*-
import io
import xlsxwriter
import base64
from odoo import api, fields, models
import logging
_logger = logging.getLogger(__name__)
from datetime import datetime, timedelta

class DetailsSaleOrderWizard(models.TransientModel):
    _name = 'details.sale.order.wizard'
    _description = 'Detalle de Ventas'

    date_from = fields.Date(string="Fecha Desde", required=True)
    date_to = fields.Date(string="Fecha Hasta", required=True)
    brand_id = fields.Many2one('marca', string="Marca")
    family_id = fields.Many2one('familia', string="Familia")
    vendor_id = fields.Many2one('res.partner', string="Proveedor", domain=[('supplier_rank', '>', 0)])
    customer_id = fields.Many2one('res.partner', string="Cliente", domain=[('customer_rank', '>', 0)])
    category_id = fields.Many2one('product.category', string="Categoría")

    report_file = fields.Binary('Reporte')
    report_file_name = fields.Char('Detalle de Venta')

    def action_generate_report(self):
        # Convertir fechas a datetime con horas por defecto
        _logger.info("RGBusqueda aplicado self.date_from: %s", self.date_from)
        date_from_dt = datetime.combine(self.date_from, datetime.min.time())  # 00:00:00
        date_to_dt = datetime.combine(self.date_to, datetime.max.time())  # 23:59:59
        _logger.info("RGBusqueda aplicado para la date_from_dt: %s", date_from_dt)
        # Definir el dominio
        domain = [
            ('date_order', '>=', date_from_dt),
            ('date_order', '<=', date_to_dt),
            ('state', 'in', ('sale', 'done')),
            #('id', '=', 14177),
        ]
        _logger.info("RGBusqueda aplicado para la búsqueda: %s", domain)
        if self.brand_id:
            domain.append(('product_id.marca_id', '=', self.brand_id.id))
        if self.family_id:
            domain.append(('product_id.familia_id', '=', self.family_id.id))
        if self.vendor_id:
            domain.append(('proveedor_id', '=', self.vendor_id.id))
        if self.customer_id:
            domain.append(('order_partner_id', '=', self.customer_id.id))
        if self.category_id:
            domain.append(('product_id.categ_id', '=', self.category_id.id))

        _logger.info("RGBusqueda aplicado para la domain2: %s", domain)
        sale_order_line = self.env['sale.order.line'].search(domain)
        _logger.info("RGBusqueda aplicado para la sale_order_line: %s", sale_order_line)
        # Generar el archivo Excel
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Ventas_Detalladas')
        # Ajustar el zoom
        sheet.set_zoom(85)

        # Estilos
        header_format = workbook.add_format({'bold': True, 'align': 'center', 'bg_color': '#D3D3D3'})
        date_format = workbook.add_format({'num_format': 'dd/mm/yyyy'})
        float_format = workbook.add_format({'num_format': '#,##0.00'})
        # Encabezados
        headers = ['Referencia del pedido', 'Facturas', 'Fecha de Facturación','Fecha de pedido', 'Cliente', 'Categorías de cliente',
                   'Estado de albarán', 'Estado factura', 'Usuario responsable', 'Código Proveedor', 'Proveedor',
                   'Producto', 'Marca', 'Familia', 'Sub Familia', 'Código KMC', 'EAN 13', 'Cantidad facturada',
                   'Importe facturado sin igv', 'Cantidad', 'Precio unitario', 'Descuento (%)', 'Subtotal', ]

        for col, header in enumerate(headers):
            sheet.write(0, col, header, header_format)


        # Contenido
        row = 1
        for sale in sale_order_line:
            _logger.info("RGBusquedaRecorrido recorrido sale_order_line: %s", sale)
            # Si hay facturas relacionadas, iteramos sobre ellas
            if sale.factura_ids:
                for factura in sale.factura_ids:
                    sheet.write(row, 0, sale.order_id.name or '')
                    sheet.write(row, 1, factura.name or '')
                    sheet.write_datetime(row, 2, factura.invoice_date,date_format) if factura.invoice_date else sheet.write(row, 2, '')
                    sheet.write_datetime(row, 3, sale.date_order, date_format) if sale.date_order else sheet.write(row,3,'')
                    sheet.write(row, 4, sale.order_partner_id.name or '')
                    sheet.write(row, 5, sale.category_id.name or '')
                    picking_state_mapping = {
                        'draft': 'Borrador',
                        'waiting': 'Esperando otra operación',
                        'confirmed': 'Esperando',
                        'assigned': 'Recibido',
                        'done': 'Preparado',
                        'facturado': 'Facturado',
                        'transito': 'Tránsito',
                        'entregado': 'Entregado',
                        'parcial': 'Entregado parcial',
                        'devuelto': 'Devuelto',
                        'cancel': 'Cancelado',
                    }

                    sheet.write(row, 6, picking_state_mapping.get(sale.picking_state, ''))
                    invoice_state_mapping = {
                        'upselling': 'Oportunidad de upselling',
                        'invoiced': 'Facturado',
                        'to invoice': 'A facturar',
                        'no': 'Nada que Facturar'}
                    sheet.write(row, 7, invoice_state_mapping.get(sale.invoice_status, ''))
                    sheet.write(row, 8, sale.usuario_responsable.name or '')
                    sheet.write(row, 9, sale.cod_proveedor or '')
                    sheet.write(row, 10, sale.proveedor_id.name or '')
                    sheet.write(row, 11, sale.product_id.name or '')
                    sheet.write(row, 12, sale.marca_id.name or '')
                    sheet.write(row, 13, sale.familia_id.name or '')
                    sheet.write(row, 14, sale.sub_familia_id.name or '')
                    sheet.write(row, 15, sale.cod_kmc or '')
                    sheet.write(row, 16, sale.ean13 or '')
                    sheet.write_number(row, 17, sale.cantidad_facturada or 0.0, float_format)
                    sheet.write_number(row, 18, sale.importe_facturado_sin_igv or 0.0, float_format)
                    sheet.write_number(row, 19, sale.product_uom_qty or 0.0, float_format)
                    sheet.write_number(row, 20, sale.price_unit or 0.0, float_format)
                    sheet.write_number(row, 21, sale.discount or 0.0, float_format)
                    sheet.write_number(row, 22, sale.price_subtotal or 0.0, float_format)
                    row += 1
            else:
                # Si no hay facturas relacionadas, escribe los valores habituales
                sheet.write(row, 0, sale.order_id.name or '')
                sheet.write(row, 1, '')
                sheet.write(row, 2, '')
                sheet.write_datetime(row, 3, sale.date_order, date_format) if sale.date_order else sheet.write(row, 3,'')
                sheet.write(row, 4, sale.order_partner_id.name or '')
                sheet.write(row, 5, sale.category_id.name or '')
                picking_state_mapping = {
                    'draft': 'Borrador',
                    'waiting': 'Esperando otra operación',
                    'confirmed': 'Esperando',
                    'assigned': 'Recibido',
                    'done': 'Preparado',
                    'facturado': 'Facturado',
                    'transito': 'Tránsito',
                    'entregado': 'Entregado',
                    'parcial': 'Entregado parcial',
                    'devuelto': 'Devuelto',
                    'cancel': 'Cancelado',
                }

                # Línea ajustada
                sheet.write(row, 6, picking_state_mapping.get(sale.picking_state, ''))
                invoice_state_mapping = {
                'upselling': 'Oportunidad de upselling',
                'invoiced': 'Facturado',
                'to invoice': 'A facturar',
                'no': 'Nada que Facturar'}
                sheet.write(row, 7, invoice_state_mapping.get(sale.invoice_status, ''))
                sheet.write(row, 8, sale.usuario_responsable.name or '')
                sheet.write(row, 9, sale.cod_proveedor or '')
                sheet.write(row, 10, sale.proveedor_id.name or '')
                sheet.write(row, 11, sale.product_id.name or '')
                sheet.write(row, 12, sale.marca_id.name or '')
                sheet.write(row, 13, sale.familia_id.name or '')
                sheet.write(row, 14, sale.sub_familia_id.name or '')
                sheet.write(row, 15, sale.cod_kmc or '')
                sheet.write(row, 16, sale.ean13 or '')
                sheet.write_number(row, 17, sale.cantidad_facturada or 0.0, float_format)
                sheet.write_number(row, 18, sale.importe_facturado_sin_igv or 0.0, float_format)
                sheet.write_number(row, 19, sale.product_uom_qty or 0.0, float_format)
                sheet.write_number(row, 20, sale.price_unit or 0.0, float_format)
                sheet.write_number(row, 21, sale.discount or 0.0, float_format)
                sheet.write_number(row, 22, sale.price_subtotal or 0.0, float_format)
                row += 1

        # Autoajustar las columnas
        for col_num in range(len(headers)):
            sheet.set_column(col_num, col_num, 20)  # Establecer un tamaño mínimo para cada columna

        workbook.close()
        output.seek(0)

        # Guardar archivo en el wizard
        self.report_file = base64.b64encode(output.read())
        self.report_file_name = 'Detalle_pedidos.xlsx'
        output.close()

        # Abrir el archivo generado
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/?model={self._name}&id={self.id}&field=report_file&download=true&filename={self.report_file_name}',
            'target': 'new',
        }
