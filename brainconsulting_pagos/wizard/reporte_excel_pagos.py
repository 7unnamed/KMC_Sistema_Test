from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime
import io
import base64
import xlsxwriter

class PaymentExcelReportWizard(models.TransientModel):
    _name = 'payment.excel.report.wizard'
    _description = 'Wizard para generar reporte Excel de pagos'

    file_data = fields.Binary(string='Archivo', readonly=True)
    file_name = fields.Char(string='Nombre de Archivo', readonly=True)

    def action_generate_excel(self):
        """Genera el reporte Excel y lo coloca en file_data para descargar."""

        active_ids = self.env.context.get('active_ids', [])
        if not active_ids:
            raise UserError(_("No se han seleccionado registros."))

        payments = self.env['account.payment'].browse(active_ids)


        invalid_payments = payments.filtered(lambda p: p.state != 'first_approve')
        if invalid_payments:
            raise UserError(_("Debe seleccionar únicamente pagos en estado 'pre_aprobado'."))

        print(active_ids)
        print(payments)
        # active_ids = self.env.context.get('active_ids', [])
        # if not active_ids:
        #     raise UserError(_("No se han seleccionado registros."))
        #
        # print(active_ids)
        #
        # # Obtener los pagos seleccionados del modelo account.payment
        # payments = self.env['account.payment'].search([
        #     ('id', 'in', active_ids),
        #     ('state', '=', 'first_approve')
        # ])
        # print(payments)
        # if not payments:
        #     raise UserError(_("No hay pagos en estado 'pre_aprobado' para procesar."))

        today = datetime.now()
        fecha_actual = today.strftime("%d DE %B DEL %Y").upper()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Reporte de Pagos")

        worksheet.set_column('A:A', 20)
        worksheet.set_column('B:B', 20)
        worksheet.set_column('C:C', 20)
        worksheet.set_column('D:D', 15)
        worksheet.set_column('E:E', 10)
        worksheet.set_column('F:F', 20)
        worksheet.set_column('G:G', 40)

        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
        subtitle_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center'})
        header_format = workbook.add_format({
            'bold': True, 'bg_color': '#D9E1F2', 'align': 'center', 'valign': 'vcenter'
        })
        text_format = workbook.add_format({'align': 'left'})
        currency_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right'})
        total_format = workbook.add_format({
            'bold': True, 'bg_color': '#FCE4D6', 'num_format': '#,##0.00', 'align': 'right'
        })
        group_title_format = workbook.add_format({'bold': True, 'bg_color': '#B4C6E7', 'align': 'left'})

        worksheet.merge_range('A1:G1', "KMC INTERNATIONAL S.A.C", title_format)
        worksheet.merge_range('A2:G2', "PROGRAMACIÓN DE PAGOS A PROVEEDORES", subtitle_format)
        worksheet.merge_range('A3:G3', fecha_actual, subtitle_format)

        row = 5

        partners = list(set(payments.mapped('partner_id')))
        partners = sorted(partners, key=lambda p: p.name)

        for partner in partners:
            partner_payments = payments.filtered(lambda p: p.partner_id == partner)
            ruc = partner.vat or ''
            worksheet.merge_range(row, 0, row, 6, f"RUC {ruc} {partner.name}", group_title_format)
            row += 1

            headers = [
                "N° de Factura", "Fecha de emisión", "Fecha de Vencimiento.",
                "Importe S/", "Moneda", "Importe retención", "Cuenta bancaria"
            ]
            for col_num, header in enumerate(headers):
                worksheet.write(row, col_num, header, header_format)
            row += 1

            total_importe = 0.0
            total_retencion = 0.0

            for payment in partner_payments:
                worksheet.write(row, 0, payment.ref or '', text_format)
                worksheet.write(row, 1, payment.date or '', text_format)
                worksheet.write(
                    row, 2,
                    payment.date.strftime('%Y-%m-%d') if payment.date else '',
                    text_format
                )
                worksheet.write(row, 3, payment.amount, currency_format)
                worksheet.write(
                    row, 4,
                    payment.currency_id.name if payment.currency_id else '',
                    text_format
                )
                worksheet.write(row, 5, payment.detraccion, currency_format)

                if payment.partner_id.bank_ids:
                    cuentas = []
                    for bank in payment.partner_id.bank_ids:
                        banco = bank.bank_id.name if bank.bank_id else ''
                        moneda_cta = bank.moneda_bancaria.name if bank.moneda_bancaria else ''

                        tipo_cta = dict(bank._fields['tipo_cuenta'].selection).get(bank.tipo_cuenta,
                                                                                   '') if bank.tipo_cuenta else ''

                        numero_cta = bank.acc_number if bank.acc_number else ''

                        cuenta = f"{banco} / {moneda_cta} / {tipo_cta} / {numero_cta}"
                        cuentas.append(cuenta)

                    cuenta_bancaria = ' | '.join(cuentas)
                else:
                    cuenta_bancaria = ''

                worksheet.write(row, 6, cuenta_bancaria, text_format)

                total_importe += payment.amount
                total_retencion += payment.detraccion
                row += 1

            worksheet.write(row, 2, "IMPORTE TOTAL", header_format)
            worksheet.write(row, 3, total_importe, total_format)
            worksheet.write(row, 5, total_retencion, total_format)
            row += 2

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())

        self.write({
            'file_data': file_data,
            'file_name': f"Reporte_Pagos_{today.strftime('%Y%m%d')}.xlsx"
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'payment.excel.report.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
