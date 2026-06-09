import base64

from odoo import models, fields, api
from io import BytesIO
import xlsxwriter

class RetencionesReport(models.TransientModel):
    _name = 'retenciones.report'
    _description = 'Reporte de Retenciones a Proveedor'

    start_date = fields.Date(string='Fecha de inicio', required=True)
    end_date = fields.Date(string='Fecha de fin', required=True)
    company_id = fields.Many2one('res.company', string='Compañía', default=lambda self: self.env.company, required=True)

    # def get_report_data(self):
    #     self.ensure_one()
    #
    #     if not self.start_date or not self.end_date or not self.company_id:
    #         raise ValueError("Debe especificar las fechas de inicio, fin y la compañía.")
    #
    #     # Filtrar facturas en el rango de fechas y compañía seleccionada
    #     invoices = self.env['account.move'].search([
    #         ('date', '>=', self.start_date),
    #         ('date', '<=', self.end_date),
    #         ('company_id', '=', self.company_id.id),
    #         ('state', '=', 'posted'),  # Solo facturas confirmadas
    #         ('move_type', '=', 'in_invoice')  # Solo facturas de proveedor
    #     ])
    #
    #     # Generar la estructura de datos para el reporte
    #     report_data = []
    #     for invoice in invoices:
    #         retencion_lines = invoice.line_ids.filtered(
    #             lambda line: '42' in line.account_id.code)  # Ajustar según código de cuenta
    #         total_retencion = sum(retencion_lines.mapped('credit'))
    #
    #         report_data.append({
    #             'invoice_number': invoice.name,
    #             'invoice_date': invoice.date,
    #             'total_amount': invoice.amount_total,
    #             'payment_number': invoice.payment_id.name if invoice.payment_id else '',
    #             'payment_amount': invoice.payment_id.amount if invoice.payment_id else 0.0,
    #             'retencion_amount': total_retencion,
    #             'net_amount': invoice.amount_total - total_retencion,
    #         })
    #
    #     return report_data

    def get_report_data(self):
        self.ensure_one()

        if not self.start_date or not self.end_date or not self.company_id:
            raise ValueError("Debe especificar las fechas de inicio, fin y la compañía.")

        invoices = self.env['account.move'].search([
            ('date', '>=', self.start_date),
            ('date', '<=', self.end_date),
            ('company_id', '=', self.company_id.id),
            ('state', '=', 'posted'),
            ('move_type', '=', 'in_invoice'),
        ])

        grouped_data = {}
        for invoice in invoices:
            partner = invoice.partner_id
            retencion_lines = invoice.line_ids.filtered(lambda line: line.account_id and '42' in line.account_id.code)
            total_retencion = sum(retencion_lines.mapped('credit'))

            data = {
                'invoice_number': invoice.name,
                'invoice_date': invoice.date,
                'total_amount': invoice.amount_total,
                'payment_number': invoice.payment_id.name if invoice.payment_id else '',
                'payment_amount': invoice.payment_id.amount if invoice.payment_id else 0.0,
                'retencion_amount': total_retencion,
                'net_amount': invoice.amount_total - total_retencion,
            }

            if partner not in grouped_data:
                grouped_data[partner] = []
            grouped_data[partner].append(data)

        return grouped_data

    def action_generate_report(self):
        report_data = self.get_report_data()

        # Crear el archivo Excel
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Retenciones')

        # Formatos personalizados
        header_format = workbook.add_format({'bold': True, 'bg_color': '#D3D3D3'})
        bold_format = workbook.add_format({'bold': True})
        money_format = workbook.add_format({'num_format': '#,##0.00'})

        # Inicializar la fila
        row = 0

        for emisor, invoices in report_data.items():
            # Encabezado por emisor
            sheet.merge_range(row, 0, row, 7, f"Emisor: {emisor.name} - {emisor.vat or ''}", bold_format)
            row += 1
            sheet.merge_range(row, 0, row, 7, f"Receptor: {self.company_id.name} - {self.company_id.vat or ''}",
                              bold_format)
            row += 1
            sheet.write(row, 0, f"Importe Total Retenido: {sum([inv['retencion_amount'] for inv in invoices]):.2f}",
                        bold_format)
            row += 1
            sheet.write(row, 0, "Tasa (%): 3.00", bold_format)
            row += 2

            # Encabezado de columnas
            headers = ['Tipo de Documento', 'Serie', 'Número', 'Fecha Emisión', 'Total Comprobante',
                       'Nro. de Pago', 'Importe Pagado', 'Retención', 'Monto Neto a Pagar']
            for col, header in enumerate(headers):
                sheet.write(row, col, header, header_format)
            row += 1

            # Escribir facturas del emisor
            for invoice in invoices:
                invoice_number = invoice['invoice_number']
                serie, numero = invoice_number.split('-') if '-' in invoice_number else (invoice_number, '')

                sheet.write(row, 0, 'FACTURA')
                sheet.write(row, 1, serie)
                sheet.write(row, 2, numero)
                sheet.write(row, 3, str(invoice['invoice_date']))
                sheet.write(row, 4, invoice['total_amount'], money_format)
                sheet.write(row, 5, invoice['payment_number'])
                sheet.write(row, 6, invoice['payment_amount'], money_format)
                sheet.write(row, 7, invoice['retencion_amount'], money_format)
                sheet.write(row, 8, invoice['net_amount'], money_format)
                row += 1

            # Espacio entre emisores
            row += 2

        workbook.close()
        output.seek(0)

        # Crear adjunto para descargar
        attachment = self.env['ir.attachment'].create({
            'name': 'Reporte de Retenciones.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'store_fname': 'Reporte de Retenciones.xlsx',
            'res_model': self._name,
        })
        output.close()

        # Descargar el archivo
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
