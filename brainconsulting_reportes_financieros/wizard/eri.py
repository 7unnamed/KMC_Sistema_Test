# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import datetime
import calendar
import io
import base64
import xlsxwriter


class ERIReportWizard(models.TransientModel):
    _name = 'eri.report.wizard'
    _description = 'Estado de Resultados Integrales por Naturaleza'

    year = fields.Selection([(str(i), str(i)) for i in range(2024, 2051)], string='Año', required=True)
    month = fields.Selection([(str(i), calendar.month_name[i]) for i in range(1, 13)], string='Mes', required=True)
    file = fields.Binary("Archivo generado", readonly=True)
    filename = fields.Char("Nombre del archivo")


    def _get_saldo_filtrado_costo_ventas(self, codigos):
        Account = self.env['account.account']
        account_ids = Account.search(
            ['|'] * (len(codigos) - 1) + [('code', 'like', f'{code}%') for code in codigos]).ids
        if not account_ids:
            return 0.0

        date_from = datetime(int(self.year), 1, 1)
        date_to = datetime(int(self.year), int(self.month), calendar.monthrange(int(self.year), int(self.month))[1])

        domain = [
            ('date', '>=', date_from),
            ('date', '<=', date_to),
            ('account_id', 'in', account_ids),
            ('move_id.state', '=', 'posted'),
            ('name', 'not ilike', 'BPA/'),
            # ('ref', 'ilike', 'Ajuste'),
            '|', '|',
            ('ref', 'ilike', 'OUT/'),
            ('ref', 'ilike', 'IN/'),
            ('ref', 'ilike', 'Ajuste'),
        ]

        lines = self.env['account.move.line'].search(domain)
        return sum(line.debit - line.credit for line in lines)

    def _get_saldo(self, codigos=None, tipo='gasto', startswith=None):
        domain_cuentas = []
        if codigos:
            domain_cuentas = ['|'] * (len(codigos) - 1)
            for code in codigos:
                domain_cuentas.append(('code', 'like', f'{code}%'))
        elif startswith:
            domain_cuentas = [('code', 'like', f'{startswith}%')]

        accounts = self.env['account.account'].search(domain_cuentas)
        if not accounts:
            return 0.0

        date_from = datetime(int(self.year), 1, 1)
        date_to = datetime(int(self.year), int(self.month), calendar.monthrange(int(self.year), int(self.month))[1])

        move_lines = self.env['account.move.line'].search([
            ('date', '>=', date_from),
            ('date', '<=', date_to),
            ('account_id', 'in', accounts.ids),
            ('move_id.state', '=', 'posted'),
        ])

        if tipo == 'ingreso':
            return sum(line.credit - line.debit for line in move_lines)
        return sum(line.debit - line.credit for line in move_lines)


    def action_generate_eri(self):
        self.ensure_one()

        categorias = {
            'Ingresos por actividades ordinarias': ['7011100', '7012100', '7091100', '75090903'],
            'Costo de Ventas': ['6911100'],
            'Gasto de personal': ['620210','620211','62040100','62050100','62050200','6211000','621101','621103','621104','6212000','6213000','6214000','621401','6215000','621502','6220000','622101','622102','622103','622105','622106','622107','622108','622109','622110','622111','622112','622113','622114','622115','622116','622118','622119','622120','622121','622122','622123','622124','622125','622129','6230000','6240000','6250000','6271000','6272000','627202','6273000','627301','627302','6274000','627401','6275000','6276000','6277000','6280000','6291000','629101','6292000','6293000','6294100','6294200'],  # truncado por brevedad
            'Gasto de servicios prestados por terceros': ['63010100','63010501','63010502','63020101','63020102','63020109','63020201','63040302','63040304','63040305','63050100','63060100','63060101','63060300','63060400','63060500','63060600','63070101','63070102','63070103','63070104','63070300','63090301','63090302','63090303','63090304','63090309','63090311','63090313','63090314','63090317','63090318','63090319','63090320','63090321','63090322','63090323','63090324','63090325','63090326','63090327','6311100','6311200','6312000','6313000','6314000','6315000','6321000','6322000','6323000','6324000','6325000','6326000','6327000','6329000','6330000','6341000','6342100','6343200','6344000','6345000','6351000','6352000','6353000','6354000','6355000','6356000','6361000','6362000','6363000','6364000','6365000','6366000','6367000','6371000','6372000','6373000','6380000','6391000'],
            'Gastos diversos': ['65010101','65010102','65010103','65010104','65010105','65060102','65060103','65090201','65090301','65090302','65090303','65090304','65090305','65090306','65090307','65090309','65090311','65090390','65090395','65090501','65090910','6510000','6520000','6530000','6540000','6560000','6580000','6591000','6592000','6593002'],
            'Gastos de tributos': ['64010200','64030200','64030901','64090102','6411000','6412000','6413000','6414000','6415000','6416000','6419000','6420000','6431000','6432000','6433000','6434000','6439000','6442000','6443000','6451000','6452000','6453000','6454000'],
            'Gasto por provisiones y amortizaciones': ['68010200', '68010401','68010403', '68010404','68010405','68010406','68010407','68020103','68040101','6822310','6841100','6841200','6841300','6841400','6841500','6861300'],
            'Ingresos diversos': ['7599000', '7599002'],
            'Gastos Financieros': ['67030101', '67030200', '67040100', '67060100', '6734000', '6760000', '6792000'],
            'Ingresos Financieros': ['77090100', '7760000', '7792000'],
        }

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'default_date_format': 'dd/mm/yyyy'})
        worksheet = workbook.add_worksheet("ERI")

        # Desactivar las líneas de grid
        worksheet.hide_gridlines(2)

        title = workbook.add_format({'bold': True, 'font_size': 13, 'align': 'center'})
        header = workbook.add_format({'bold': True, 'font_size': 11})
        money = workbook.add_format({'num_format': '#,##0.00', 'align': 'right'})
        bold_money = workbook.add_format({'num_format': '#,##0.00', 'bold': True, 'align': 'right'})
        bold_label = workbook.add_format({'bold': True})
        percent_format = workbook.add_format({'num_format': '0.0%', 'align': 'right'})

        # Obtener datos de la empresa actual
        company = self.env.company
        company_name = company.name or ''
        company_ruc = company.vat or ''

        worksheet.write('A1', company_name, bold_label)
        worksheet.write('A2', f'RUC: {company_ruc}', bold_label)

        worksheet.merge_range('A4:E4', 'ESTADO DE RESULTADOS INTEGRALES POR NATURALEZA', title)
        worksheet.merge_range('A5:E5', f'AL 30 DE {calendar.month_name[int(self.month)].upper()} DEL {self.year}',
                              title)
        worksheet.merge_range('A6:E6', '(Cifras expresadas en Soles)', title)

        worksheet.set_column('A:A', 45)
        worksheet.set_column('B:B', 6)
        worksheet.set_column('C:C', 20)
        worksheet.set_column('D:D', 10)

        row = 8

        ingresos = self._get_saldo(categorias['Ingresos por actividades ordinarias'], 'ingreso')
        # costo = self._get_saldo(categorias['Costo de Ventas'], 'gasto')
        costo = self._get_saldo_filtrado_costo_ventas(
            codigos=categorias['Costo de Ventas']
        )

        bruto = ingresos - costo
        base_row = row + 1  # Excel row for ingresos base (1-based)

        worksheet.write(row, 0, 'Ingresos por actividades ordinarias')
        # worksheet.write(row, 1, 1)
        worksheet.write(row, 2, ingresos, money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)
        row += 1

        worksheet.write(row, 0, 'Costo de Ventas')
        # worksheet.write(row, 1, 2)
        worksheet.write(row, 2, costo, money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)
        row += 1

        worksheet.write(row, 0, 'Ganancia o Pérdida bruta', bold_label)
        # worksheet.write(row, 1, 3)
        worksheet.write(row, 2, bruto, bold_money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)
        row += 2

        worksheet.write(row, 0, 'Gastos Operativos', bold_label)
        row += 1
        gastos_op = 0
        # for i, k in enumerate(['Gasto de personal', 'Gasto de servicios prestados por terceros', 'Gastos diversos',
        #                        'Gastos de tributos', 'Gasto por provisiones y amortizaciones'], start=1):
        #     monto = self._get_saldo(categorias[k], 'gasto')
        for k in [
            'Gasto de personal',
            'Gasto de servicios prestados por terceros',
            'Gastos diversos',
            'Gastos de tributos',
            'Gasto por provisiones y amortizaciones'
        ]:
            if k == 'Gasto de servicios prestados por terceros':
                monto = self._get_saldo(startswith='63', tipo='gasto')
            elif k == 'Gastos diversos':
                monto = self._get_saldo(startswith='65', tipo='gasto')
            elif k == 'Gastos de tributos':
                monto = self._get_saldo(startswith='64', tipo='gasto')
            else:
                monto = self._get_saldo(codigos=categorias[k], tipo='gasto')

            worksheet.write(row, 0, k)
            worksheet.write(row, 2, monto, money)
            worksheet.write_formula(row, 3, f'=C{row+1}/C{base_row}', percent_format)
            gastos_op += monto
            row += 1

        operativa = bruto - gastos_op
        worksheet.write(row, 0, 'Ganancia o Pérdida operativa', bold_label)
        # worksheet.write(row, 1, 18)
        worksheet.write(row, 2, operativa, bold_money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)
        row += 2

        worksheet.write(row, 0, 'Otros ingresos y egresos', bold_label)
        row += 1
        otros_ingresos = self._get_saldo(categorias['Ingresos diversos'], 'ingreso')
        gastos_fin = self._get_saldo(categorias['Gastos Financieros'], 'gasto')
        ingresos_fin = self._get_saldo(categorias['Ingresos Financieros'], 'ingreso')

        worksheet.write(row, 0, 'Ingresos diversos')
        # worksheet.write(row, 1, 1)
        worksheet.write(row, 2, otros_ingresos, money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)
        row += 1

        worksheet.write(row, 0, 'Gastos Financieros')
        # worksheet.write(row, 1, 2)
        worksheet.write(row, 2, gastos_fin, money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)
        row += 1

        worksheet.write(row, 0, 'Ingresos Financieros')
        # worksheet.write(row, 1, 3)
        worksheet.write(row, 2, ingresos_fin, money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)
        row += 1

        antes_ajuste = operativa + otros_ingresos - gastos_fin + ingresos_fin
        worksheet.write(row, 0, 'Ganancia o Pérdida antes de ajustes e impuestos', bold_label)
        # worksheet.write(row, 1, 24)
        worksheet.write(row, 2, antes_ajuste, bold_money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)
        row += 2

        worksheet.write(row, 0, 'R.E.I', bold_label)
        row += 1

        worksheet.write(row, 0, 'Ganancia o Pérdida antes de impuestos', bold_label)
        # worksheet.write(row, 1, 24)
        worksheet.write(row, 2, antes_ajuste, bold_money)
        worksheet.write_formula(row, 3, f'=C{row + 1}/C{base_row}', percent_format)

        workbook.close()
        output.seek(0)
        self.write({
            'file': base64.b64encode(output.read()),
            'filename': f'ERI_{self.month}_{self.year}.xlsx',
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'eri.report.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }