# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.relativedelta
from datetime import datetime
import calendar

from odoo import api, fields, models
from odoo.exceptions import UserError,ValidationError
from odoo.tools.misc import format_date

MESES = {
    1: 'ENERO',
    2: 'FEBRERO',
    3: 'MARZO',
    4: 'ABRIL',
    5: 'MAYO',
    6: 'JUNIO',
    7: 'JULIO',
    8: 'AGOSTO',
    9: 'SEPTIEMBRE',
    10: 'OCTUBRE',
    11: 'NOVIEMBRE',
    12: 'DICIEMBRE',
}


class ReportPleBalance(models.Model):
    _name = 'report.ple.balance'
    _description = 'BALANCE DE COMPROBACION'

    name = fields.Char(
        string='Nombre',
        default='/',
    )
    date_from = fields.Date(string='Fecha Desde', default=lambda self: fields.Date.from_string('2024-07-31'))
    date_to = fields.Date(
        string='Fecha Hasta',
        store=True,
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.company.currency_id,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.user.company_id,
    )
    line_ids = fields.One2many(
        comodel_name='report.ple.balance.line',
        inverse_name='ple_id',
        string='Detalle del libro',
        readonly=True,
    )

    @api.constrains('date_from')
    def _check_date_from(self):
        for record in self:
            if record.date_from and record.date_from < fields.Date.from_string('2024-07-31'):
                raise ValidationError("La fecha 'Desde' no puede ser anterior al 31 de Julio 2024.")

    @api.depends("date_from")
    def _compute_date(self):
        if self.date_from:
            fir_date = self.date_from.replace(day=1)
            d2 = fir_date + dateutil.relativedelta.relativedelta(months=1)
            last_day = d2 - dateutil.relativedelta.relativedelta(days=1)
            self.date_to = last_day
        else:
            self.date_to = False
        return

    @api.model
    def action_create_ple_config(self):
        for line in self.env['res.company'].search([]):
            ple_configuration_id = self.env['ple.configuration'].search([
                ('company_id', '=', line.id),
                ('report_type', '=', 'balance'),
            ])
            if not ple_configuration_id:
                self.env['ple.configuration'].create({
                    'company_id': line.id,
                    'report_type': 'balance',
                })
            else:
                if len(ple_configuration_id) > 1:
                    raise UserError('No puede haber más de una configuración para el Reporte de Balances')

    @api.model
    def create(self, vals):
        res = super(ReportPleBalance, self).create(vals)
        res.update({'name': self.env['ir.sequence'].next_by_code(self._name)})
        return res


    def generar(self):
        ple_configuration_id = self.env['ple.configuration'].search([
            ('company_id', '=', self.env.company.id),
            ('report_type', '=', 'balance'),
        ])
        if not ple_configuration_id:
            raise UserError('No existe configuración para el Reporte de Balances')

        self.line_ids.unlink()
        lineas = []

        # === SUMAS DEL MES ===
        domain_mes = [
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
            ('account_id', 'in', ple_configuration_id.accounts_ids.ids),
            ('company_id', '=', self.company_id.id),
        ]
        grouped_mes = self.env['account.move.line'].read_group(
            domain_mes,
            ['debit', 'credit'],
            ['account_id']
        )
        sumas_por_cuenta = {g['account_id'][0]: g for g in grouped_mes}

        # === SALDOS INICIALES ===
        domain_ini = [
            ('date', '<', self.date_from),
            ('move_id.state', '=', 'posted'),
            ('account_id', 'in', ple_configuration_id.accounts_ids.ids),
            ('company_id', '=', self.company_id.id),
        ]
        grouped_ini = self.env['account.move.line'].read_group(
            domain_ini,
            ['debit', 'credit'],
            ['account_id']
        )
        saldos_ini_por_cuenta = {g['account_id'][0]: g for g in grouped_ini}

        for account_id in ple_configuration_id.accounts_ids:
            codigo = account_id.code or ''
            if codigo == '6911100':
                def _get_saldo_filtrado_costo_ventas(self, codigos):
                    Account = self.env['account.account']
                    account_ids = Account.search(
                        ['|'] * (len(codigos) - 1) + [('code', 'like', f'{code}%') for code in codigos]).ids
                    if not account_ids:
                        return 0.0

                    date_from = datetime(self.date_from.year, self.date_from.month, 1)
                    date_to = datetime(self.date_to.year, self.date_to.month,
                                       calendar.monthrange(self.date_to.year, self.date_to.month)[1])

                    domain = [
                        ('date', '>=', date_from),
                        ('date', '<=', date_to),
                        ('account_id', 'in', account_ids),
                        ('move_id.state', '=', 'posted'),
                        ('name', 'not ilike', 'BPA/'),
                        '|','|',
                        ('ref', 'ilike', 'OUT/'),
                        ('ref', 'ilike', 'IN/'),
                        ('ref', 'ilike', 'Ajuste')
                    ]

                    lines = self.env['account.move.line'].search(domain)
                    return sum(line.debit - line.credit for line in lines)

                saldo_costo_ventas = _get_saldo_filtrado_costo_ventas(self, ['6911100'])

                lineas.append((0, 0, {
                    'account_id': account_id.id,
                    'currency_id': self.currency_id.id,
                    'saldo_ini_debe': 0.0,
                    'saldo_ini_haber': 0.0,
                    'suma_debe': saldo_costo_ventas if saldo_costo_ventas > 0 else 0.0,
                    'suma_haber': abs(saldo_costo_ventas) if saldo_costo_ventas < 0 else 0.0,
                    'saldo_deudor': saldo_costo_ventas if saldo_costo_ventas > 0 else 0.0,
                    'saldo_acreedor': abs(saldo_costo_ventas) if saldo_costo_ventas < 0 else 0.0,
                    'transferencia_debe': 0.0,
                    'transferencia_haber': 0.0,
                    'inventario_activo': 0.0,
                    'inventario_pasivo': 0.0,
                    'resultado_perdida': saldo_costo_ventas if saldo_costo_ventas > 0 else 0.0,
                    'resultado_ganancia': abs(saldo_costo_ventas) if saldo_costo_ventas < 0 else 0.0,
                }))
                continue

            # Tratamiento
            # especial
            # para
            # la
            # cuenta
            # EXISTENCIAS
            # 2011100
            if codigo == '2011100':
                lines = self.env['account.move.line'].search([
                    ('date', '>=', self.date_from),
                    ('date', '<=', self.date_to),
                    ('account_id', '=', account_id.id),
                    ('move_id.state', '=', 'posted'),
                    ('ref', 'not ilike', 'BPA/'),
                    ('company_id', '=', self.company_id.id),
                ])

                suma_debe = sum(l.debit for l in lines)
                suma_haber = sum(l.credit for l in lines)

                ini_lines = self.env['account.move.line'].search([
                    ('date', '<', self.date_from),
                    ('account_id', '=', account_id.id),
                    ('move_id.state', '=', 'posted'),
                    ('ref', 'not ilike', 'BPA/'),
                    ('company_id', '=', self.company_id.id),
                ])

                saldo_ini_debe = sum(l.debit for l in ini_lines)
                saldo_ini_haber = sum(l.credit for l in ini_lines)

                saldo_ini = saldo_ini_debe - saldo_ini_haber
                if saldo_ini >= 0:
                    saldo_ini_debe = saldo_ini
                    saldo_ini_haber = 0.0
                else:
                    saldo_ini_debe = 0.0
                    saldo_ini_haber = abs(saldo_ini)

                saldo_final_debe = saldo_ini_debe + suma_debe
                saldo_final_haber = saldo_ini_haber + suma_haber
                saldo_dif = saldo_final_debe - saldo_final_haber

                saldo_deudor = saldo_dif if saldo_dif > 0 else 0.0
                saldo_acreedor = abs(saldo_dif) if saldo_dif < 0 else 0.0

                lineas.append((0, 0, {
                    'account_id': account_id.id,
                    'currency_id': self.currency_id.id,
                    'saldo_ini_debe': saldo_ini_debe,
                    'saldo_ini_haber': saldo_ini_haber,
                    'suma_debe': suma_debe,
                    'suma_haber': suma_haber,
                    'saldo_deudor': saldo_deudor,
                    'saldo_acreedor': saldo_acreedor,
                    'transferencia_debe': saldo_deudor if account_id.balance_comprobacion == 'transferencia' else 0.0,
                    'transferencia_haber': saldo_acreedor if account_id.balance_comprobacion == 'transferencia' else 0.0,
                    'inventario_activo': saldo_deudor if account_id.balance_comprobacion == 'inventario' else 0.0,
                    'inventario_pasivo': saldo_acreedor if account_id.balance_comprobacion == 'inventario' else 0.0,
                    'resultado_perdida': saldo_deudor if account_id.balance_comprobacion == 'resultado' else 0.0,
                    'resultado_ganancia': saldo_acreedor if account_id.balance_comprobacion == 'resultado' else 0.0,
                }))
                continue

            datos_suma = sumas_por_cuenta.get(account_id.id, {})
            suma_debe = datos_suma.get('debit') or 0.0
            suma_haber = datos_suma.get('credit') or 0.0

            # if self.date_from.month == 1 and (codigo.startswith('6') or codigo.startswith('7')) or codigo.startswith('940001') or codigo.startswith('950001') or codigo.startswith('970001'):
            #     saldo_ini_debe = 0.0
            #     saldo_ini_haber = 0.0
            # else:
            #     datos_ini = saldos_ini_por_cuenta.get(account_id.id, {})
            #     saldo_ini_debe = datos_ini.get('debit') or 0.0
            #     saldo_ini_haber = datos_ini.get('credit') or 0.0

            if self.date_from.month == 1 and (
                    codigo.startswith('6') or codigo.startswith('7') or
                    codigo.startswith('940001') or codigo.startswith('950001') or codigo.startswith('970001')
            ):
                saldo_ini_debe = 0.0
                saldo_ini_haber = 0.0
            else:
                datos_ini = saldos_ini_por_cuenta.get(account_id.id, {})
                debe = datos_ini.get('debit', 0.0)
                haber = datos_ini.get('credit', 0.0)
                saldo_ini = debe - haber

                if saldo_ini >= 0:
                    saldo_ini_debe = saldo_ini
                    saldo_ini_haber = 0.0
                else:
                    saldo_ini_debe = 0.0
                    saldo_ini_haber = abs(saldo_ini)

            saldo_final_debe = saldo_ini_debe + suma_debe
            saldo_final_haber = saldo_ini_haber + suma_haber
            saldo_dif = saldo_final_debe - saldo_final_haber

            saldo_deudor = saldo_dif if saldo_dif > 0 else 0.0
            saldo_acreedor = abs(saldo_dif) if saldo_dif < 0 else 0.0

            lineas.append((0, 0, {
                'account_id': account_id.id,
                'currency_id': self.currency_id.id,
                'saldo_ini_debe': saldo_ini_debe,
                'saldo_ini_haber': saldo_ini_haber,
                'suma_debe': suma_debe,
                'suma_haber': suma_haber,
                'saldo_deudor': saldo_deudor,
                'saldo_acreedor': saldo_acreedor,
                'transferencia_debe': saldo_deudor if account_id.balance_comprobacion == 'transferencia' else 0.0,
                'transferencia_haber': saldo_acreedor if account_id.balance_comprobacion == 'transferencia' else 0.0,
                'inventario_activo': saldo_deudor if account_id.balance_comprobacion == 'inventario' else 0.0,
                'inventario_pasivo': saldo_acreedor if account_id.balance_comprobacion == 'inventario' else 0.0,
                'resultado_perdida': saldo_deudor if account_id.balance_comprobacion == 'resultado' else 0.0,
                'resultado_ganancia': saldo_acreedor if account_id.balance_comprobacion == 'resultado' else 0.0,
            }))

        self.write({'line_ids': lineas})

    def descargar_excel(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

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
        data_style = wb.add_format({
            'border': 1, 'num_format': '#,##0.00'
        })
        total_style = wb.add_format({
            'bold': True, 'border': 1,
            'num_format': '#,##0.00',
            'bg_color': '#F4F4F4'
        })

        # ws.merge_range('A2:N2', 'BALANCE DE COMPROBACION DEL MES DE {0} DE {1}'.format(
        #     MESES[self.date_from.month], self.date_from.year), titulo_style)
        ws.merge_range('A2:N2', 'BALANCE DE COMPROBACION', titulo_style)
        ws.write(2, 0, 'PERÍODO:', subtitulo_style)
        ws.write(2, 1, '{0} AL {1}'.format(
            format_date(self.env, fields.Date.to_string(self.date_from)),
            format_date(self.env, fields.Date.to_string(self.date_to))
        ), subtitulo_style)
        ws.write(3, 0, 'MONEDA:', subtitulo_style)
        ws.write(3, 1, self.currency_id.currency_unit_label.upper(), subtitulo_style)

        ws.write(5, 0, 'CUENTA', cabecera_style)
        ws.write(5, 1, 'DESCRIPCION', cabecera_style)
        ws.merge_range('C6:D6', 'SALDO INICIAL', cabecera_style)
        ws.merge_range('E6:F6', 'SUMAS', cabecera_style)
        ws.merge_range('G6:H6', 'SALDOS', cabecera_style)
        ws.merge_range('I6:J6', 'TRANSFERENCIA', cabecera_style)
        ws.merge_range('K6:L6', 'INVENTARIOS', cabecera_style)
        ws.merge_range('M6:N6', 'RESULTADOS', cabecera_style)

        headers = ['DEBE', 'HABER'] * 6
        for i in range(12):
            ws.write(6, 2 + i, headers[i], cabecera_style)

        total_cols = {
            'saldo_ini_debe': 0.0,
            'saldo_ini_haber': 0.0,
            'suma_debe': 0.0,
            'suma_haber': 0.0,
            'saldo_deudor': 0.0,
            'saldo_acreedor': 0.0,
            'transferencia_debe': 0.0,
            'transferencia_haber': 0.0,
            'inventario_activo': 0.0,
            'inventario_pasivo': 0.0,
            'resultado_perdida': 0.0,
            'resultado_ganancia': 0.0,
        }

        for num, line in enumerate(self.line_ids):
            row = 7 + num
            ws.write(row, 0, line.account_id.code or '', data_style)
            ws.write(row, 1, line.account_id.name or '', data_style)
            ws.write(row, 2, line.saldo_ini_debe or 0.00, data_style)
            ws.write(row, 3, line.saldo_ini_haber or 0.00, data_style)
            ws.write(row, 4, line.suma_debe or 0.00, data_style)
            ws.write(row, 5, line.suma_haber or 0.00, data_style)
            ws.write(row, 6, line.saldo_deudor or 0.00, data_style)
            ws.write(row, 7, line.saldo_acreedor or 0.00, data_style)
            ws.write(row, 8, line.transferencia_debe or 0.00, data_style)
            ws.write(row, 9, line.transferencia_haber or 0.00, data_style)
            ws.write(row, 10, line.inventario_activo or 0.00, data_style)
            ws.write(row, 11, line.inventario_pasivo or 0.00, data_style)
            ws.write(row, 12, line.resultado_perdida or 0.00, data_style)
            ws.write(row, 13, line.resultado_ganancia or 0.00, data_style)

            for key in total_cols:
                total_cols[key] += getattr(line, key, 0.0)

        last_data_row = 7 + len(self.line_ids)

        ws.write(last_data_row, 0, 'TOTALES', total_style)
        ws.write(last_data_row, 1, '', total_style)
        col = 2
        for key in total_cols:
            ws.write(last_data_row, col, total_cols[key], total_style)
            col += 1

        resultado_transferencia = total_cols['transferencia_debe'] - total_cols['transferencia_haber']
        resultado_inventario = total_cols['inventario_pasivo'] - total_cols['inventario_activo']
        resultado_resultado = total_cols['resultado_ganancia'] - total_cols['resultado_perdida']

        row_resultado = last_data_row + 1
        ws.write(row_resultado, 0, 'RESULTADO DEL EJERCICIO O PERIODO', total_style)
        ws.write(row_resultado, 1, '', total_style)
        for i in range(2, 8):
            ws.write(row_resultado, i, '', total_style)
        ws.write(row_resultado, 8, resultado_transferencia, total_style)
        ws.write(row_resultado, 9, '', total_style)
        ws.write(row_resultado, 10, '', total_style)
        ws.write(row_resultado, 11, resultado_inventario, total_style)
        ws.write(row_resultado, 12, resultado_resultado, total_style)
        ws.write(row_resultado, 13, '', total_style)

        row_total_general = row_resultado + 1
        ws.write(row_total_general, 0, 'TOTAL GENERAL', total_style)
        ws.write(row_total_general, 1, '', total_style)
        ws.write(row_total_general, 2, total_cols['saldo_ini_debe'], total_style)
        ws.write(row_total_general, 3, total_cols['saldo_ini_haber'], total_style)
        ws.write(row_total_general, 4, total_cols['suma_debe'], total_style)
        ws.write(row_total_general, 5, total_cols['suma_haber'], total_style)
        ws.write(row_total_general, 6, total_cols['saldo_deudor'], total_style)
        ws.write(row_total_general, 7, total_cols['saldo_acreedor'], total_style)
        ws.write(row_total_general, 8, total_cols['transferencia_debe'] + resultado_transferencia, total_style)
        ws.write(row_total_general, 9, total_cols['transferencia_haber'], total_style)
        ws.write(row_total_general, 10, total_cols['inventario_activo'], total_style)
        ws.write(row_total_general, 11, total_cols['inventario_pasivo'] + resultado_inventario, total_style)
        ws.write(row_total_general, 12, total_cols['resultado_perdida'] + resultado_resultado, total_style)
        ws.write(row_total_general, 13, total_cols['resultado_ganancia'], total_style)

        ws.set_column('A:A', 14)
        ws.set_column('B:B', 40)
        ws.set_column('C:N', 15)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            inicio = '{0}{1:02d}{2:02d}'.format(self.date_from.year, self.date_from.month, self.date_from.day)
            fin = '{0}{1:02d}{2:02d}'.format(self.date_to.year, self.date_to.month, self.date_to.day)
            filename_field = 'PLE_COMPROBACION_{0}_{1}'.format(inicio, fin)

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
            raise UserError('Hubo un error en la descarga')


class ReportPleBalanceLine(models.Model):
    _name = 'report.ple.balance.line'
    _description = 'Detalle de registro diario'
    _order = 'account_code asc'

    ple_id = fields.Many2one(comodel_name='report.ple.balance')
    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta contable',
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Denominación',
    )
    suma_debe = fields.Monetary(string='Suma Debe')
    suma_haber = fields.Monetary(string='Suma Hber')
    saldo_deudor = fields.Monetary(string='Saldo Deudor')
    saldo_acreedor = fields.Monetary(string='Saldo Acreedor')
    transferencia_debe = fields.Monetary(string='Transferencia Debe')
    transferencia_haber = fields.Monetary(string='Transferencia Haber')
    inventario_activo = fields.Monetary(string='Inventario Activo')
    inventario_pasivo = fields.Monetary(string='Inventario Pasivo')
    resultado_perdida = fields.Monetary(string='Resultado Perdida')
    resultado_ganancia = fields.Monetary(string='Resultado Ganancia')
    saldo_ini_debe = fields.Monetary(string='Saldo Inicial Debe')
    saldo_ini_haber = fields.Monetary(string='Saldo Inicial Haber')

    account_code = fields.Char(related='account_id.code', store=True)

