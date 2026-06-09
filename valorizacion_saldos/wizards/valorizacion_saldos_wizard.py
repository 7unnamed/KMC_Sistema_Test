import base64
import io
import xlsxwriter
from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import datetime, time
from dateutil.relativedelta import relativedelta
import pytz
class ValorizacionSaldosWizard(models.TransientModel):
    _name = 'valorizacion.saldos.wizard'
    _description = 'Generar Reporte de Valorización de Saldos'

    date_start = fields.Date(string="Inicio", required=True)
    date_end = fields.Date(string="Fin", required=True)
    filecontent = fields.Binary(string="Archivo Excel")
    filename = fields.Char(string="Nombre del Archivo", store=True)

    product_ids = fields.Many2many(
        comodel_name='product.product',
        string='Productos específicos',
    )

    familia_ids = fields.Many2many(
        comodel_name='familia',
        string='Familias específicas',
    )

    subfamilia_ids = fields.Many2many(
        comodel_name='sub.familia',
        string='Subfamilias específicas',
    )


    def action_export_excel(self):
        if self.date_start > self.date_end:
            raise UserError('La fecha de inicio no puede ser mayor que la fecha fin')
        data = self._get_data()
        return self._export_excel(data)

    def _get_data(self):
        dominio_productos = []
        if self.product_ids:
            dominio_productos.append(('id', 'in', self.product_ids.ids))
        if self.familia_ids:
            dominio_productos.append(('product_tmpl_id.familia_id', 'in', self.familia_ids.ids))
        if self.subfamilia_ids:
            dominio_productos.append(('product_tmpl_id.sub_familia_id', 'in', self.subfamilia_ids.ids))

        product_ids = self.env['product.product'].search(dominio_productos)

        # Obtener la fecha previa al inicio
        fch_inicio = datetime.combine(self.date_end, time(0, 0, 0))
        fch_inicio_prev = self.date_end
        # Obtener saldo final usando la función nativa de  para todos los almacenes
        quantities = product_ids.with_context()._compute_quantities_dict(
            lot_id=None, owner_id=None, package_id=None, from_date=None, to_date=fch_inicio_prev
        )

        # Definir el mapeo de tipos de productos
        product_type_mapping = {
            'product': 'P',
            'consu': 'C',
            'service': 'S'
        }

        data = []
        for product in product_ids:
            # Obtener saldo final desde Odoo
            saldo_final = quantities.get(product.id, {}).get('qty_available', 0.0)

            # Obtener la última valoración
            last_valuation = self.env['stock.valuation.layer'].sudo().search([
                ('create_date', '<=', self.date_end),
                ('product_id', '=', product.id),
            ], order='create_date desc', limit=1)

            # Costo unitario y final basados en la última valoración
            costo_unitario = last_valuation.unit_cost if last_valuation else 0.0
            costo_final = saldo_final * costo_unitario  # Se multiplica por el saldo final

            data.append({
                'product': product.name,  # Descripción
                'familia': product.product_tmpl_id.familia_id.name or "",  # Familia
                'familia_id': product.product_tmpl_id.familia_id.id or "",  # ID Familia
                'subfamilia': product.product_tmpl_id.sub_familia_id.name or "",  # Subfamilia
                'subfamilia_id': product.product_tmpl_id.sub_familia_id.id or "",  # ID Subfamilia
                'codigo_producto': product.product_tmpl_id.default_code or "",  # Código del producto
                'tipo_producto': product_type_mapping.get(product.type, ""),  # Mapeo de tipo de producto
                'unidad_medida': product.uom_id.name or "",  # Unidad de medida
                'saldo_final': saldo_final,  # Saldo final (de Odoo)
                'costo_unitario': costo_unitario,  # Costo unitario
                'costo_final': costo_final,  # Valor total = Saldo final * Costo unitario
            })

        return data

    def _export_excel(self, stock_moves):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet("VALORIZACION DE SALDOS")

        # Definir formatos
        header_format = workbook.add_format({
            'bold': True,
            'font_color': 'white',
            'bg_color': '#305496',
            'align': 'left',
            'valign': 'vcenter',
            'border': 1
        })
        # Definir formatos
        header1_format = workbook.add_format({
            'bold': True,
            'font_color': 'white',
            'bg_color': '#305496',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })
        cell_report = workbook.add_format({'border': 1, 'align': 'left'})
        cell_format = workbook.add_format({'border': 1, 'align': 'center'})
        total_format = workbook.add_format({
            'bold': True,
            'bg_color': '#305496',
            'font_color': 'white',
            'border': 1,
            'num_format': '#,##0.00'  # Formato numérico con separador de miles y 2 decimales
        })
        number_format = workbook.add_format({
            'bold': True,
            'border': 1,
            'num_format': '#,##0.00'  # Formato numérico con separador de miles y 2 decimales
        })

        # Escribir cabecera
        sheet.merge_range('A1:N1', 'KMC INTERNATIONAL S.A.C.', header_format)
        sheet.merge_range('A2:N3', 'VALORIZACION SALDOS', header1_format)

        tz_lima = pytz.timezone("America/Lima")

        # Formatear fechas en "DE"
        date_start_formatted = datetime.strptime(str(self.date_start), "%Y-%m-%d").strftime("%d/%m/%Y")
        date_end_formatted = datetime.strptime(str(self.date_end), "%Y-%m-%d").strftime("%d/%m/%Y")

        # Obtener la fecha y hora actual en UTC-5
        processed_datetime = datetime.now(pytz.utc).astimezone(tz_lima).strftime("%d/%m/%Y %H:%M:%S")

        # Aplicar los valores formateados en la hoja de Excel
        sheet.merge_range('A4:N4', f'DE: {date_start_formatted} A : {date_end_formatted}', cell_format)
        sheet.merge_range('A5:N5', f'Procesado en: {processed_datetime}', cell_report)

        # Definir encabezados
        headers = ["LINEA", "LIN", "GRUPO", "GRU", "ELEM", "REF. FABRICA",
                   "DESCRIPCION", "PROD/SERV/CONSUMO", "CUENTA INVENTARIO", "F.ULT.COMP", "CANTIDAD", "COSTO UNITARIO",
                   "VALOR TOTAL", "UNIDAD"]

        for col, header in enumerate(headers):
            sheet.write(6, col, header, header_format)

        row = 7
        cost_total = 0
        for move in stock_moves:
            sheet.write(row, 0, move.get('familia', ""), cell_format)  # Familia
            sheet.write(row, 1, move.get('familia_id', ""), cell_format)  # ID Familia
            sheet.write(row, 2, move.get('subfamilia', ""), cell_format)  # Subfamilia
            sheet.write(row, 3, move.get('subfamilia_id', ""), cell_format)  # ID Subfamilia
            sheet.write(row, 4, "", cell_format)  # ELEM (no se especifica en _get_data)
            sheet.write(row, 5, move.get('codigo_producto', ""), cell_format)  # REF. FABRICA (Código del producto)
            sheet.write(row, 6, move.get('product', ""), cell_format)  # Descripción
            sheet.write(row, 7, move.get('tipo_producto', ""), cell_format)  # PROD/SERV/CONSUMO
            sheet.write(row, 8, "", cell_format)  # Cuenta Inventario (vacío)
            sheet.write(row, 9, "", cell_format)  # F.ULT.COMP (vacío)

            # **Valores corregidos**
            sheet.write(row, 10, move.get('saldo_final', 0), number_format)  # Saldo Final
            sheet.write(row, 11, move.get('costo_unitario', 0), number_format)  # Costo Unitario
            sheet.write(row, 12, move.get('costo_final', 0), number_format)  # Costo Final
            sheet.write(row, 13, move.get('unidad_medida', ""), cell_format)  # Unidad de medida

            cost_total += move.get('costo_final', 0)
            row += 1

        # Total
        sheet.merge_range(row, 0, row, 11, "TOTAL", total_format)
        sheet.write(row, 12, cost_total, total_format)

        workbook.close()
        output.seek(0)
        data = output.getvalue()
        output.close()

        # Generar nombre de archivo
        filename = f'Valorizacion_Saldos_{self.date_start}_{self.date_end}.xlsx'
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(data),
            'store_fname': filename,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        # Devolver la URL de descarga
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
