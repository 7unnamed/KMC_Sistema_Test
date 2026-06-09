from odoo import models, fields
import base64
from datetime import datetime
from datetime import datetime, timedelta
import pytz
import calendar

class KiwaReportWizard(models.TransientModel):
    _name = 'kiwa.report.wizard'
    _description = 'Wizard para generar reporte Kiwa'

    month = fields.Selection([
        ('01', 'Enero'), ('02', 'Febrero'), ('03', 'Marzo'), ('04', 'Abril'),
        ('05', 'Mayo'), ('06', 'Junio'), ('07', 'Julio'), ('08', 'Agosto'),
        ('09', 'Septiembre'), ('10', 'Octubre'), ('11', 'Noviembre'), ('12', 'Diciembre')
    ], string="Mes", required=True)

    year = fields.Selection([(str(year), str(year)) for year in range(2021, 2061)], string="Año", required=True)

    def generate_report(self):
        # Asegúrate de convertir año y mes a enteros
        year = int(self.year)
        month = int(self.month)

        # Zona horaria America/Lima
        lima_tz = pytz.timezone('America/Lima')

        # Primer día del mes a las 00:00:00
        start_date_naive = datetime(year, month, 1, 0, 0, 0)
        start_date = lima_tz.localize(start_date_naive)

        # Último día del mes a las 23:59:59
        last_day = calendar.monthrange(year, month)[1]
        end_date_naive = datetime(year, month, last_day, 23, 59, 59)
        end_date = lima_tz.localize(end_date_naive)

        sale_orders = self.env['sale.order'].search([
            ('date_order', '>=', start_date),
            ('date_order', '<=', end_date),
            ('state', 'not in', ['cancel', 'draft']),
            ('order_line.product_id.marca_id.name', '=', 'AMA TIME'),
        ])
        
        report_data = self.env['report.report_kiwa.kiwa_xlsx_report'].generate_xlsx_report({}, sale_orders)

        attachment = self.env['ir.attachment'].create({
            'name': 'Reporte_Kiwa.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(report_data),
            'store_fname': 'Reporte_Kiwa.xlsx',
            'res_model': 'kiwa.report.wizard',
            'res_id': self.id,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }
