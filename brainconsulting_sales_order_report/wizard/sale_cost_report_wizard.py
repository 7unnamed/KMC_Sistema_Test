import io
import base64
import xlsxwriter
from odoo import models, fields, api
from odoo.exceptions import UserError
from odoo.tools.misc import format_date

class SaleCostReportWizard(models.TransientModel):
    _name = 'sale.cost.report.wizard'
    _description = 'Reporte de Costo de Ventas'

    date_start = fields.Date('Fecha Inicio', required=True)
    date_end = fields.Date('Fecha Fin', required=True)
    order_ids = fields.Many2many('sale.order', string='Pedidos')
    partner_id = fields.Many2one('res.partner', string='Proveedor')
    marca_id = fields.Many2one('marca', string='Marca')
    product_ids = fields.Many2many('product.product', string='Productos')

    def descargar_excel(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Costo de Ventas')

        titulo_style = wb.add_format({
            'font_name': 'Calibri', 'font_size': 11, 'bold': True,
            'bg_color': '#D9D9D9', 'align': 'center'
        })
        subtitulo_style = wb.add_format({
            'font_name': 'Calibri', 'font_size': 10, 'bold': True
        })
        cabecera_style = wb.add_format({
            'font_name': 'Calibri', 'font_color': '#FFFFFF', 'bg_color': '#394746',
            'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'text_wrap': True, 'border_color': '#FFFFFF'
        })
        data_style = wb.add_format({'font_name': 'Calibri', 'border': 1, 'font_size': 10})

        ws.merge_range('A2:I2', 'REPORTE DE COSTO DE VENTAS', titulo_style)
        ws.write(2, 0, 'PERÍODO:', subtitulo_style)
        ws.write(2, 1, '{0} AL {1}'.format(
            format_date(self.env, self.date_start),
            format_date(self.env, self.date_end)
        ), subtitulo_style)

        headers = ['Pedido', 'Proveedor', 'Marca', 'Producto', 'Costo de Producto', 'Cantidad', 'Precio de Venta', 'EAN13', 'Cliente']
        for col, header in enumerate(headers):
            ws.write(5, col, header, cabecera_style)

        domain = [
            ('date_order', '>=', self.date_start),
            ('date_order', '<=', self.date_end),
            ('state', 'in', ['sale', 'done']),
            ('picking_state', 'in', ['entregado']),
        ]
        if self.order_ids:
            domain.append(('id', 'in', self.order_ids.ids))
        if self.product_ids:
            domain.append(('order_line.product_id', 'in', self.product_ids.ids))

        orders = self.env['sale.order'].search(domain)
        row = 6
        for order in orders:
            for line in order.order_line:
                if self.marca_id and line.product_id.product_tmpl_id.marca_id != self.marca_id:
                    continue

                if self.partner_id:
                    proveedores = line.product_id.seller_ids.mapped('name')
                    if self.partner_id not in proveedores:
                        continue

                if self.product_ids and line.product_id not in self.product_ids:
                    continue

                if line.qty_delivered == 0:
                    continue



                moves = line.move_ids.filtered(
                    lambda m: m.state == 'done' and m.product_id == line.product_id
                )
                costo_unitario = 0.0
                if moves:
                    valuation_layers = self.env['stock.valuation.layer'].search([
                        ('stock_move_id', 'in', moves.ids),
                        ('product_id', '=', line.product_id.id)
                    ])
                    total_value = sum(v.value for v in valuation_layers)
                    total_qty = sum(v.quantity for v in valuation_layers if v.quantity)
                    costo_unitario = round(total_value / total_qty, 2) if total_qty else 0.0

                precio_unit = (
                                      line.product_uom_qty and (line.price_subtotal / line.product_uom_qty)
                              ) or 0.0
                proveedor = line.product_id.seller_ids and line.product_id.seller_ids[0].name.name or ''
                ws.write(row, 0, order.name, data_style)
                ws.write(row, 1, proveedor, data_style)
                ws.write(row, 2, line.product_id.product_tmpl_id.marca_id.name or '', data_style)
                ws.write(row, 3, line.product_id.display_name, data_style)
                ws.write(row, 4, costo_unitario, data_style)
                ws.write(row, 5, line.product_uom_qty, data_style)
                ws.write(row, 6, line.price_unit, data_style)
                ws.write(row, 7, line.product_id.ean13 or '', data_style)
                ws.write(row, 8, order.partner_id.name, data_style)
                row += 1

        ws.set_column('A:I', 18)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'REPORTE_COSTO_VENTAS'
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
            raise UserError('No se encontraron datos para exportar.')