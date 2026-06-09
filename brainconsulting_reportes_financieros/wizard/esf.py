# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError
import calendar
import io
import base64
from datetime import datetime
import xlsxwriter


class FinancialReportWizard(models.TransientModel):
    _name = 'financial.report.wizard'
    _description = 'Generador Estado de Situación Financiera'

    year = fields.Selection([(str(i), str(i)) for i in range(2024, 2051)], string='Año', required=True)
    month = fields.Selection([(str(i), calendar.month_name[i]) for i in range(1, 13)], string='Mes', required=True)
    file = fields.Binary("Archivo generado", readonly=True)
    filename = fields.Char("Nombre del archivo")

    def _get_saldo(self, codigos, signo='activo'):
        """
        Suma acumulada a la fecha de corte, sin cargar líneas en memoria.
        - 'activo'  -> devuelve (debit - credit)
        - 'pasivo'  -> devuelve (credit - debit) = -(balance)
        Los códigos se tratan como PREFIJOS (code LIKE 'xxx%').
        """
        # Fecha de corte = último día del mes
        year = int(self.year)
        month = int(self.month)
        last_day = calendar.monthrange(year, month)[1]
        fecha_corte = datetime(year, month, last_day)

        domain = [
            ('company_id', '=', self.env.company.id),
            ('move_id.state', '=', 'posted'),
            ('date', '<=', fecha_corte),
            ('display_type', '=', False),  # evita secciones/subtotales
        ]

        # Filtro por prefijos de código
        if codigos:
            domain += ['|'] * (len(codigos) - 1)
            for pref in codigos:
                domain.append(('account_id.code', '=like', f'{pref}%'))

        # Caso especial inventarios (tu regla original)
        if codigos and '2011100' in codigos:
            domain.append(('ref', 'not ilike', 'BPA/'))

        rg = self.env['account.move.line'].sudo().read_group(domain, ['balance:sum'], [])
        # En Odoo 14 la suma suele venir en 'balance', no en 'balance_sum'
        balance_sum = 0.0
        if rg:
            balance_sum = rg[0].get('balance', rg[0].get('balance_sum', 0.0)) or 0.0

        return -balance_sum if signo == 'pasivo' else balance_sum

    def action_generate_esf(self):
        self.ensure_one()

        categorias = {
            'Efectivo y Equivalente de Efectivo': ['1041022', '1041011', '1041013', '1041023', '1041017', '1041018', '1041019', '1041020', '1041021'],
            'Cuentas por Cobrar Comerciales': ['1212000', '1212002','121200','1212003','1212004'],
            'Cuentas por cobrar a Personal': ['1411000', '1413000'],
            'Cuentas por Cobrar Diversas': ['1624001','1643000', '1699001','1699000'],
            'Existencias': ['2011100'],
            'Activo Diferido.': ['37030101', '37030102', '37030103', '37030104', '37030105', '37030106', '37030107', '37030108', '37030109', '3711000', '3712000', '3721000', '3722000', '3731000', '3732000'],
            'Tributos y Aportes (Crédito Fiscal)': ['4011100', '4011400', '4011300', '4017100', '4018600'],
            'Activos adquiridos en leasing (neto)': ['45020106'],
            'Propiedad, planta y equipo (neto)': ['3311100', '3321100', '3324100', '3325100', '3341100', '3342100', '3351100', '3352100', '3352200', '3361100', '3361101', '3362100', '3363100', '3369100', '3369101', '3371100', '3372100', '3380100'],
            'Intangibles (neto)': ['3431100'],
            'Activo Diferido': ['37030101', '37030102', '37030103', '37030104', '37030105', '37030106', '37030107', '37030108', '37030109', '3711000', '3712000', '3721000', '3722000', '3731000', '3732000'],
            'Tributos y Aportes por Pagar': ['4011100', '4011400', '4011300', '4017100', '4018600'],
            'Remuneraciones por pagar': ['413101','4170000','4111000', '4114000', '4151000', '4115000', '4190000', '4130000', '4170001', '4170002', '4170003', '417004'],
            'Cuentas por Pagar Comerciales': ['42010203','4211000', '4212000', '4212002', '4212003', '4212005', '4220000', '4220001', '4230000', '4240000', '4241001', '4241002'],
            'Obligaciones Financieras (<12 meses)': ['45010101', '45010102', '45010103', '45010104', '45010105', '45020106', '45020107', '45020108', '45020109', '45050101', '45050102', '45050103', '45050104', '45050206', '45050207', '45050208', '45050209'],
            'Obligaciones Financieras (>12 meses)': ['45010101', '45010102', '45010103', '45010104', '45010105', '45020106', '45020107', '45020108', '45020109', '45050101', '45050102', '45050103', '45050104', '45050206', '45050207', '45050208', '45050209'],
            'Capital': ['5011000', '5012000', '5020000'],
            'Resultados Acumulados': ['5911000', '5912000'],
        }

        # Último día real del mes
        year = int(self.year)
        month = int(self.month)
        ultimo_dia = calendar.monthrange(year, month)[1]

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet("ESF")
        worksheet.hide_gridlines(2)

        bold = workbook.add_format({'bold': True, 'font_size': 11})
        bold_title = workbook.add_format({'bold': True, 'font_size': 13, 'align': 'center'})
        bold_center = workbook.add_format({'bold': True, 'align': 'center'})
        header_bg = workbook.add_format({'bold': True, 'bg_color': '#DCE6F1', 'border': 1, 'align': 'center'})
        section_bg = workbook.add_format({'bold': True, 'bg_color': '#D9EAD3', 'border': 1})
        money_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right'})
        percent_format = workbook.add_format({'num_format': '0.0%', 'align': 'right'})
        bold_border = workbook.add_format({'bold': True, 'border': 1, 'align': 'center'})
        resaltado = workbook.add_format({'bg_color': '#FFFF00', 'bold': True})

        worksheet.merge_range('A1:D1', 'ESTADO DE SITUACION FINANCIERA', bold_title)
        worksheet.merge_range('A2:D2', f'AL {ultimo_dia} DE {calendar.month_name[month].upper()} DEL {year}', bold_center)
        worksheet.merge_range('A3:D3', '(Cifras expresadas en Soles)', bold_center)

        worksheet.set_column('A:A', 45)
        worksheet.set_column('B:B', 6)
        worksheet.set_column('C:C', 18)
        worksheet.set_column('D:D', 12)

        row = 5
        worksheet.write(row, 0, "ACTIVO", bold)
        row += 1
        worksheet.write(row, 0, "ACTIVO CORRIENTE", header_bg)

        keys_activo_corriente = [
            'Efectivo y Equivalente de Efectivo',
            'Cuentas por Cobrar Comerciales',
            'Cuentas por cobrar a Personal',
            'Cuentas por Cobrar Diversas',
            'Existencias',
            'Activo Diferido.',
            'Tributos y Aportes (Crédito Fiscal)',
        ]

        total_activo_corriente = 0.0
        for key in keys_activo_corriente:
            row += 1
            if key == 'Cuentas por Cobrar Comerciales':
                saldo_principal = self._get_saldo(categorias[key], 'activo')
                saldo_restado = self._get_saldo(['1220000', '46090203'], 'activo')
                saldo = saldo_principal + saldo_restado
            else:
                saldo = self._get_saldo(categorias[key], 'activo')

            total_activo_corriente += saldo
            worksheet.write(row, 0, key)
            worksheet.write(row, 2, saldo, money_format)
            worksheet.write(row, 3, '')

        row += 1
        worksheet.write(row, 0, "TOTAL ACTIVO CORRIENTE", section_bg)
        worksheet.write(row, 2, total_activo_corriente, money_format)

        row += 2
        worksheet.write(row, 0, "ACTIVO NO CORRIENTE", header_bg)
        keys_activo_no_corr = [
            'Activos adquiridos en leasing (neto)',
            'Propiedad, planta y equipo (neto)',
            'Intangibles (neto)',
            'Activo Diferido',
        ]

        total_activo_nocorriente = 0.0
        for key in keys_activo_no_corr:
            row += 1
            if key == 'Activos adquiridos en leasing (neto)':
                saldo_leasing = self._get_saldo(categorias[key], 'activo')
                saldo_restado = self._get_saldo(['3934100'], 'activo')
                saldo = saldo_leasing - saldo_restado
            elif key == 'Propiedad, planta y equipo (neto)':
                # Sumatoria por prefijo de códigos 33 y 39
                saldo_33 = self._get_saldo(['33'], 'activo')
                saldo_39 = self._get_saldo(['39'], 'activo')
                saldo = saldo_33 + saldo_39
            else:
                saldo = self._get_saldo(categorias[key], 'activo')

            total_activo_nocorriente += saldo
            worksheet.write(row, 0, key)
            worksheet.write(row, 2, abs(saldo), money_format)
            worksheet.write(row, 3, '')

        row += 1
        worksheet.write(row, 0, "TOTAL ACTIVO NO CORRIENTE", section_bg)
        worksheet.write(row, 2, total_activo_nocorriente, money_format)

        total_activo = total_activo_corriente + total_activo_nocorriente
        row += 2
        worksheet.write(row, 0, "TOTAL ACTIVO", bold_border)
        worksheet.write(row, 2, total_activo, money_format)

        # PASIVO Y PATRIMONIO
        row += 3
        worksheet.write(row, 0, "PASIVO Y PATRIMONIO", bold)
        row += 1
        worksheet.write(row, 0, "PASIVO CORRIENTE", header_bg)

        keys_pasivo_corr = [
            'Tributos y Aportes por Pagar',
            'Remuneraciones por pagar',
            'Cuentas por Pagar Comerciales',
            'Obligaciones Financieras (<12 meses)',
        ]

        total_pasivo_corr = 0.0
        for key in keys_pasivo_corr:
            row += 1
            saldo = self._get_saldo(categorias[key], 'pasivo')
            total_pasivo_corr += saldo
            worksheet.write(row, 0, key)
            worksheet.write(row, 2, abs(saldo), money_format)
            worksheet.write(row, 3, '')

        row += 1
        worksheet.write(row, 0, "TOTAL PASIVO CORRIENTE", section_bg)
        worksheet.write(row, 2, total_pasivo_corr, money_format)

        row += 2
        worksheet.write(row, 0, "PASIVO NO CORRIENTE", header_bg)
        total_pasivo_nocorr = self._get_saldo(categorias['Obligaciones Financieras (>12 meses)'], 'pasivo')
        row += 1
        worksheet.write(row, 0, 'Obligaciones Financieras')
        worksheet.write(row, 2, total_pasivo_nocorr, money_format)

        row += 1
        worksheet.write(row, 0, "TOTAL PASIVO NO CORRIENTE", section_bg)
        worksheet.write(row, 2, total_pasivo_nocorr, money_format)

        row += 2
        worksheet.write(row, 0, "PATRIMONIO", header_bg)
        keys_patrimonio = ['Capital', 'Resultados Acumulados']
        total_patrimonio = 0.0
        saldos_patrimonio = {}

        for key in keys_patrimonio:
            row += 1
            saldo = self._get_saldo(categorias[key], 'pasivo')
            saldos_patrimonio[key] = saldo
            total_patrimonio += saldo
            worksheet.write(row, 0, key)
            worksheet.write(row, 2, saldo, money_format)

        # Resultado del ejercicio (cuadre)
        resultado_ejercicio = total_activo - total_pasivo_corr - total_pasivo_nocorr \
                              - saldos_patrimonio.get('Capital', 0.0) \
                              - saldos_patrimonio.get('Resultados Acumulados', 0.0)
        row += 1
        worksheet.write(row, 0, "Resultado del ejercicio", resaltado)
        worksheet.write(row, 2, resultado_ejercicio, money_format)

        total_patrimonio += resultado_ejercicio
        row += 1
        worksheet.write(row, 0, "TOTAL PATRIMONIO", section_bg)
        worksheet.write(row, 2, total_patrimonio, money_format)

        total_pasivo_patrimonio = total_pasivo_corr + total_pasivo_nocorr + total_patrimonio
        row += 2
        worksheet.write(row, 0, "TOTAL PASIVO Y PATRIMONIO", bold_border)
        worksheet.write(row, 2, total_pasivo_patrimonio, money_format)

        workbook.close()
        output.seek(0)

        self.write({
            'file': base64.b64encode(output.read()),
            'filename': f'ESF_{self.month}_{self.year}.xlsx',
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'financial.report.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
