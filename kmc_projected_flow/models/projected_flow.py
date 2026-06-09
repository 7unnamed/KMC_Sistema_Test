from odoo import models, fields, api
import io
import xlsxwriter
import base64
from datetime import datetime, timedelta
from odoo.exceptions import UserError
from odoo.tools.misc import format_date


class ProjectedFlow(models.Model):
    _name = 'kmc.projected.flow'
    _description = 'Proyección de Flujo de Caja'

    name = fields.Char(
        string='Nombre',
        default='/',
        compute='_compute_name',
        store=True,
    )
    date_from = fields.Date(string='Fecha Desde')
    date_to = fields.Date(string='Fecha Hasta')

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.user.company_id,
    )
    line_ids = fields.One2many(
        comodel_name='kmc.projected.flow.line',
        inverse_name='rojected_flow_id',
        string='Detalle del libro',
        readonly=True,
    )

    excel_file = fields.Binary(string='Archivo Excel')
    file_name = fields.Char(string='Nombre del archivo')

    @api.depends('date_from', 'date_to')
    def generar(self):
        for record in self:
            if record.date_from and record.date_to:
                record.name = 'Flujo Proyectado {0} => {1}'.format(
                    format_date(self.env, fields.Date.to_string(record.date_from)),
                    format_date(self.env, fields.Date.to_string(record.date_to)),
                )
                # Llamamos a cargar_lineas_diario cuando se definen las fechas
                record.cargar_lineas_diario()

    def cargar_lineas_diario(self):
        for record in self:
            if record.date_from and record.date_to:
                viernes = self._obtener_ultimos_tres_viernes(record.date_from, record.date_to)

                list_category = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']

                move_lines = self.env['account.move.line'].search([
                    ('date', '>=', record.date_from),
                    ('date', '<=', record.date_to),
                    ('category', 'in', list_category)
                ])

                grouped_lines = {}
                for line in move_lines:
                    account_id = line.account_id.id
                    category = line.category

                    key = (account_id, category)

                    if key not in grouped_lines:
                        grouped_lines[key] = {
                            'account_account_id': line.account_id,
                            'category': category,
                            'total_monto_pen': [0, 0, 0],
                            'total_monto_usd': [0, 0, 0],
                        }

                    for i, viernes_fecha in enumerate(viernes):
                        if line.date <= viernes_fecha:
                            if line.currency_id.name == 'PEN':
                                grouped_lines[key]['total_monto_pen'][i] += line.amount_currency
                            elif line.currency_id.name == 'USD':
                                grouped_lines[key]['total_monto_usd'][i] += line.amount_currency

                # Crear las líneas en el modelo 'kmc.projected.flow.line'
                for (account_id, category), group in grouped_lines.items():
                    # Crear una sola línea para cada cuenta y categoría
                    self.env['kmc.projected.flow.line'].create({
                        'rojected_flow_id': record.id,
                        'date': viernes[0],
                        'amount_pen_friday_1': group['total_monto_pen'][0],
                        'amount_usd_friday_1': group['total_monto_usd'][0],
                        'amount_pen_friday_2': group['total_monto_pen'][1],
                        'amount_usd_friday_2': group['total_monto_usd'][1],
                        'amount_pen_friday_3': group['total_monto_pen'][2],
                        'amount_usd_friday_3': group['total_monto_usd'][2],
                        'category': group['category'],
                        'account_type_id': group['account_account_id'].user_type_id.id,
                        'account_account_id': group['account_account_id'].id,
                    })

    def _obtener_ultimos_tres_viernes(self, date_from, date_to):
        """
        Esta función devuelve los tres últimos viernes dentro del rango de fechas dado.
        """
        viernes = []
        current_date = fields.Date.from_string(date_to)

        # Encontrar el primer viernes dentro del rango
        while current_date.weekday() != 4:
            current_date -= timedelta(days=1)

        # Agregar los tres viernes
        for _ in range(3):
            viernes.append(current_date)
            current_date -= timedelta(weeks=1)

        viernes.reverse()  # Asegurarnos de que los viernes estén en orden ascendente
        return viernes

    def generate_excel_report(self):
        self.ensure_one()

        # Crear el libro de Excel en memoria
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Flujo Proyectado')

        # Formatos
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'font_size': 12,
            'bg_color': '#E2EFDA',
            'border': 1
        })

        subheader_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'font_size': 10,
            'bg_color': '#E2EFDA',
            'border': 1
        })

        date_format = workbook.add_format({
            'align': 'center',
            'num_format': 'dd/mm/yyyy',
            'border': 1
        })

        currency_format_pen = workbook.add_format({
            'num_format': '#,##0.00',
            'border': 1
        })

        currency_format_usd = workbook.add_format({
            'num_format': '#,##0.00',
            'border': 1,
        })

        category_format = workbook.add_format({
            'bold': True,
            'bg_color': '#E2EFDA',
            'border': 1
        })

        # Cabecera
        worksheet.merge_range('A1:G2', 'KMC INTERNATIONAL SAC', header_format)
        worksheet.write('A3', 'RUC: 20516804484')

        # Obtener los últimos tres viernes
        viernes = self._obtener_ultimos_tres_viernes(self.date_from, self.date_to)

        # Configurar columnas
        worksheet.set_column('A:A', 30)
        worksheet.set_column('B:C', 12)
        worksheet.set_column('D:E', 12)
        worksheet.set_column('F:G', 12)
        worksheet.set_column('H:H', 12)

        # Escribir encabezados de fechas
        row = 4
        worksheet.write(row, 0, '', subheader_format)

        for i, fecha in enumerate(viernes):
            col = 1 + (i * 2)
            worksheet.merge_range(row, col, row, col + 1, fecha.strftime('%d/%m/%Y'), subheader_format)
            worksheet.write(row + 2, col, 'S/.', subheader_format)
            worksheet.write(row + 2, col + 1, '$.', subheader_format)

        row += 3

        # Agrupar líneas por categoría
        lines_by_category = {}
        for line in self.line_ids:
            if line.category not in lines_by_category:
                lines_by_category[line.category] = []
            lines_by_category[line.category].append(line)

        # Escribir datos por categoría
        for category in sorted(lines_by_category.keys()):
            # Escribir título de categoría
            category_label = dict(self.line_ids.fields_get()['category']['selection'])[category]
            worksheet.write(row, 0, category_label, category_format)
            for i in range(6):  # 3 viernes * 2 columnas
                worksheet.write(row, 1 + i, '', category_format)
            row += 1

            # Escribir líneas de la categoría
            for line in lines_by_category[category]:
                worksheet.write(row, 0, line.account_account_id.name or '')

                # Montos para cada viernes
                worksheet.write(row, 1, line.amount_pen_friday_1 or 0, currency_format_pen)
                worksheet.write(row, 2, line.amount_usd_friday_1 or 0, currency_format_usd)
                worksheet.write(row, 3, line.amount_pen_friday_2 or 0, currency_format_pen)
                worksheet.write(row, 4, line.amount_usd_friday_2 or 0, currency_format_usd)
                worksheet.write(row, 5, line.amount_pen_friday_3 or 0, currency_format_pen)
                worksheet.write(row, 6, line.amount_usd_friday_3 or 0, currency_format_usd)

                row += 1

            # Espacio entre categorías
            row += 1

        workbook.close()
        output.seek(0)

        # Guardar el archivo en el registro
        self.write({
            'file_name': f'Flujo_Proyectado_{fields.Date.today()}.xlsx',
            'excel_file': base64.b64encode(output.read())
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/kmc.projected.flow/{self.id}/excel_file/{self.file_name}?download=true',
            'target': 'self',
        }


class ProjectedFlowLine(models.Model):
    _name = 'kmc.projected.flow.line'
    _order = 'sequence'
    _description = 'Detalle de registro diario'

    sequence = fields.Integer(string='Secuencia')
    rojected_flow_id = fields.Many2one(comodel_name='kmc.projected.flow')
    date = fields.Date(string='Fecha', required=True)

    category = fields.Selection([
        ('A', '(A) Saldo Inicial'),
        ('B', '(B) Ingresos'),
        ('C', '(C) Egresos'),
        ('D', '(D) mpuestos y Aportes'),
        ('E', '(E) Poveedores'),
        ('F', '(F) Obligaciones Financieras'),
        ('G', '(G) Otros Gastos Corrientes'),
        ('H', '(A+B-C) Saldo final')
    ], string="Categoría", required=True)

    account_type_id = fields.Many2one(
        comodel_name='account.account.type',
        string='Tipo',
    )
    account_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta',
    )

    amount_pen_friday_1 = fields.Float(string='Monto PEN (1)')
    amount_usd_friday_1 = fields.Float(string='Monto USD (1)')
    amount_pen_friday_2 = fields.Float(string='Monto PEN (2)')
    amount_usd_friday_2 = fields.Float(string='Monto USD (2)')
    amount_pen_friday_3 = fields.Float(string='Monto PEN (3)')
    amount_usd_friday_3 = fields.Float(string='Monto USD (3)')
