# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.parser

from odoo import fields, models, api
from odoo.exceptions import UserError


class ConfigFormatoComparativo(models.Model):
    _name = 'config.formato.comparativo'

    name = fields.Char(
        string='Nombre',
        default='Configuración de formato comparativo 3 años',
    )
    ingresos_ids = fields.Many2many(
        comodel_name='account.account',
        string='Ingresos por actividades ordinarias',
    )
    costo_venta_id = fields.Many2one(
        comodel_name='account.account',
        string='Costo ventas',
    )
    gastos_personal_ids = fields.Many2many(
        comodel_name='account.account',
        string='Gastos de personal',
        relation='config_formato_comparativo_gastos_personal_rel',
    )
    gastos_servicios_terceros_ids = fields.Many2many(
        comodel_name='account.account',
        string='Gastos de servicios de terceros',
        relation='config_formato_comparativo_gastos_servicios_terceros_rel',
    )
    gastos_diversos_ids = fields.Many2many(
        comodel_name='account.account',
        string='Gastos diversos',
        relation='config_formato_comparativo_gastos_diversos_rel',
    )
    gastos_tributos_ids = fields.Many2many(
        comodel_name='account.account',
        string='Gastos de tributos',
        relation='config_formato_comparativo_gastos_tributos_rel',
    )
    gastos_proviciones_ids = fields.Many2many(
        comodel_name='account.account',
        string='Gastos de proviciones',
        relation='config_formato_comparativo_gastos_proviciones_rel',
    )
    ingresos_diversos_ids = fields.Many2many(
        comodel_name='account.account',
        string='Ingresos diversos',
        relation='config_formato_comparativo_ingresos_diversos_rel',
    )
    gastos_financieros_ids = fields.Many2many(
        comodel_name='account.account',
        string='Gastos financieros',
        relation='config_formato_comparativo_gastos_financieros_rel',
    )
    ingresos_financieros_ids = fields.Many2many(
        comodel_name='account.account',
        string='Ingresos financieros',
        relation='config_formato_comparativo_ingresos_financieros_rel',
    )

    def action_config_formato_comparativo(self):
        action = self.env['ir.actions.actions']._for_xml_id('kmc_custom.config_formato_comparativo_open_action')
        config_gasto_servicio_tercero_id = self.search([], limit=1)
        if config_gasto_servicio_tercero_id:
            action['res_id'] = config_gasto_servicio_tercero_id.id
        return action

    def action_formato_comparativo(self):
        config_gasto_servicio_tercero_id = self.search([], limit=1)

        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 18,
            'bold': True,
        })

        cabecera_style = wb.add_format({
            'bold': True,
            'font_size': 13,
            'align': 'center',
            'border': 1,
        })

        data_titulo_style = wb.add_format({
            'underline': 1,
            'bold': True,
        })

        data_number_style = wb.add_format({
            'num_format': '0.00',
        })

        data_porcentaje_style = wb.add_format({
            'num_format': '0.00%',
            'right': 1,
        })

        data_separacion_style = wb.add_format({
            'right': 1,
        })

        sub_total_number_style = wb.add_format({
            'top': 1,
            'num_format': '0.00',
        })

        ano_actual = fields.Datetime.context_timestamp(self, fields.Datetime.now()).year

        ws.write(0, 0, 'ESTADO DE RESULTADOS INTEGRALES COMPARATIVOS', titulo_style)
        ws.write(2, 0, 'Rubro', cabecera_style)
        ws.write(2, 1, 'Importe {0}'.format(ano_actual - 2), cabecera_style)
        ws.write(2, 2, 'Año {0}'.format(ano_actual - 2), cabecera_style)
        ws.write(2, 3, '% Vertical', cabecera_style)
        ws.write(2, 4, 'Importe {0}'.format(ano_actual - 1), cabecera_style)
        ws.write(2, 5, 'Año {0}'.format(ano_actual - 1), cabecera_style)
        ws.write(2, 6, '% Vertical', cabecera_style)
        ws.write(2, 7, '{0} vs {1}'.format(ano_actual - 1, ano_actual - 2), cabecera_style)
        ws.write(2, 8, 'Importe {0}'.format(ano_actual), cabecera_style)
        ws.write(2, 9, 'Año {0}'.format(ano_actual), cabecera_style)
        ws.write(2, 10, '% Vertical', cabecera_style)
        ws.write(2, 11, '{0} vs {1}'.format(ano_actual, ano_actual - 1), cabecera_style)

        num = 0
        ipao = {}
        ipaoc = {}
        cv = {}
        gpb = {}
        gp = {}
        gpc = {}
        gsppt = {}
        gspptc = {}
        gd = {}
        gdc = {}
        gt = {}
        gtc = {}
        gpr = {}
        gprc = {}
        gpo = {}
        idi = {}
        idic = {}
        gf ={}
        gfc = {}
        ifi = {}
        ific = {}
        gpaai = {}
        fila_inicial = 3

        ws.write(fila_inicial, 0, 'Ingresos por actividades ordinarias', data_titulo_style)
        for x in range(2, -1, -1):
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.ingresos_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))
            ipao[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial, 2, total, data_number_style)
                ws.write(fila_inicial, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial, 5, total, data_number_style)
                ws.write(fila_inicial, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial, 7, (total / ipao[str(ano_actual - x - 1)]) - 1 if ipao[str(ano_actual - x - 1)] else 0, data_porcentaje_style)
            else:
                ws.write(fila_inicial, 9, total, data_number_style)
                ws.write(fila_inicial, 10, 1, data_porcentaje_style)
                ws.write(fila_inicial, 11, (total / ipao[str(ano_actual - x - 1)]) - 1 if ipao[str(ano_actual - x - 1)] else 0, data_porcentaje_style)

            for num, account_id in enumerate(config_gasto_servicio_tercero_id.ingresos_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in ipaoc:
                    if str(account_id.id) in ipaoc[str(ano_actual - x)]:
                        ipaoc[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        ipaoc[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    ipaoc[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 1, 0, "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 1, 1, account_total, data_number_style)
                    ws.write(fila_inicial + num + 1, 3, account_total / total if total else 0, data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 1, 4, account_total, data_number_style)
                    ws.write(fila_inicial + num + 1, 6, account_total / total if total else 0, data_porcentaje_style)
                    ws.write(fila_inicial + num + 1, 7, (account_total / ipaoc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if ipaoc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 1, 8, account_total, data_number_style)
                    ws.write(fila_inicial + num + 1, 10, account_total / total if total else 0, data_porcentaje_style)
                    ws.write(fila_inicial + num + 1, 11, (account_total / ipaoc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if ipaoc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)

            ws.write(fila_inicial + num + 2, 0, 'Costo de Ventas', data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', '=', config_gasto_servicio_tercero_id.costo_venta_id.id),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))) * -1
            cv[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 2, 2, total, data_number_style)
                ws.write(fila_inicial + num + 2, 3, total / ipao[str(ano_actual - x)] if ipao[str(ano_actual - x)] else 0, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 2, 5, total, data_number_style)
                ws.write(fila_inicial + num + 2, 6, total / ipao[str(ano_actual - x)] if ipao[str(ano_actual - x)] else 0, data_porcentaje_style)
                ws.write(fila_inicial + num + 2, 7, (total / cv[str(ano_actual - x - 1)]) - 1 if cv[str(ano_actual - x - 1)] else 0, data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 2, 9, total, data_number_style)
                ws.write(fila_inicial + num + 2, 10, total / ipao[str(ano_actual - x)] if ipao[str(ano_actual - x)] else 0, data_porcentaje_style)
                ws.write(fila_inicial + num + 2, 11, (total / cv[str(ano_actual - x - 1)]) - 1 if cv[str(ano_actual - x - 1)] else 0, data_porcentaje_style)

            ws.write(fila_inicial + num + 3, 0, 'Ganancia o Pérdida bruta', data_titulo_style)
            gpb[str(ano_actual - x)] = ipao[str(ano_actual - x)] + cv[str(ano_actual - x)]
            if x == 2:
                ws.write(fila_inicial + num + 3, 2, gpb[str(ano_actual - x)], sub_total_number_style)
                ws.write(fila_inicial + num + 3, 3, gpb[str(ano_actual - x)] / ipao[str(ano_actual - x)] if ipao[str(ano_actual - x)] else 0, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 3, 5, gpb[str(ano_actual - x)], sub_total_number_style)
                ws.write(fila_inicial + num + 3, 6, gpb[str(ano_actual - x)] / ipao[str(ano_actual - x)] if ipao[str(ano_actual - x)] else 0, data_porcentaje_style)
                ws.write(fila_inicial + num + 3, 7, (gpb[str(ano_actual - x)] / gpb[str(ano_actual - x - 1)]) - 1 if gpb[str(ano_actual - x - 1)] else 0, data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 3, 9, gpb[str(ano_actual - x)], sub_total_number_style)
                ws.write(fila_inicial + num + 3, 10, gpb[str(ano_actual - x)] / ipao[str(ano_actual - x)] if ipao[str(ano_actual - x)] else 0, data_porcentaje_style)
                ws.write(fila_inicial + num + 3, 11, (gpb[str(ano_actual - x)] / gpb[str(ano_actual - x - 1)]) - 1 if gpb[str(ano_actual - x - 1)] else 0, data_porcentaje_style)

            ws.write(fila_inicial + num + 4, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 4, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 4, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 4, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 4, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 5, 0, 'Gasto de personal', data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.gastos_personal_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))) * -1
            gp[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 5, 2, total, data_number_style)
                ws.write(fila_inicial + num + 5, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 5, 5, total, data_number_style)
                ws.write(fila_inicial + num + 5, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 5, 7, (total / gp[str(ano_actual - x - 1)]) - 1 if gp[str(ano_actual - x - 1)] else 0, data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 5, 9, total, data_number_style)
                ws.write(fila_inicial + num + 5, 10, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 5, 11, (total / gp[str(ano_actual - x - 1)]) - 1 if gp[str(ano_actual - x - 1)] else 0, data_porcentaje_style)
            num2 = 0
            for num2, account_id in enumerate(config_gasto_servicio_tercero_id.gastos_personal_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in gpc:
                    if str(account_id.id) in gpc[str(ano_actual - x)]:
                        gpc[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        gpc[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    gpc[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 6 + num2, 0, "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 6 + num2, 1, account_total, data_number_style)
                    ws.write(fila_inicial + num + 6 + num2, 3, account_total / total if total else 0, data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 6 + num2, 4, account_total, data_number_style)
                    ws.write(fila_inicial + num + 6 + num2, 6, account_total / total if total else 0, data_porcentaje_style)
                    ws.write(fila_inicial + num + 6 + num2, 7, (account_total / gpc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if gpc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 6 + num2, 8, account_total, data_number_style)
                    ws.write(fila_inicial + num + 6 + num2, 10, account_total / total if total else 0, data_porcentaje_style)
                    ws.write(fila_inicial + num + 6 + num2, 11, (account_total / gpc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if gpc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)

            ws.write(fila_inicial + num + 7 + num2, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 7 + num2, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 7 + num2, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 7 + num2, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 7 + num2, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 8 + num2, 0, 'Gasto de servicios prestados por terceros', data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.gastos_servicios_terceros_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))) * -1
            gsppt[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 8 + num2, 2, total, data_number_style)
                ws.write(fila_inicial + num + 8 + num2, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 8 + num2, 5, total, data_number_style)
                ws.write(fila_inicial + num + 8 + num2, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 8 + num2, 7,
                         (total / gsppt[str(ano_actual - x - 1)]) - 1 if gsppt[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 8 + num2, 9, total, data_number_style)
                ws.write(fila_inicial + num + 8 + num2, 10, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 8 + num2, 11,
                         (total / gsppt[str(ano_actual - x - 1)]) - 1 if gsppt[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            num3 = 0
            for num3, account_id in enumerate(config_gasto_servicio_tercero_id.gastos_servicios_terceros_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in gspptc:
                    if str(account_id.id) in gspptc[str(ano_actual - x)]:
                        gspptc[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        gspptc[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    gspptc[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 9 + num2 + num3, 0, "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 9 + num2 + num3, 1, account_total, data_number_style)
                    ws.write(fila_inicial + num + 9 + num2 + num3, 3, account_total / total if total else 0,
                             data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 9 + num2 + num3, 4, account_total, data_number_style)
                    ws.write(fila_inicial + num + 9 + num2 + num3, 6, account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 9 + num2 + num3, 7,
                             (account_total / gspptc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gspptc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 9 + num2 + num3, 8, account_total, data_number_style)
                    ws.write(fila_inicial + num + 9 + num2 + num3, 10, account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 9 + num2 + num3, 11,
                             (account_total / gspptc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gspptc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)

            ws.write(fila_inicial + num + 10 + num2 + num3, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 10 + num2 + num3, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 10 + num2 + num3, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 10 + num2 + num3, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 10 + num2 + num3, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 11 + num2 + num3, 0, 'Gastos diversos', data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.gastos_diversos_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))) * -1
            gd[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 11 + num2 + num3, 2, total, data_number_style)
                ws.write(fila_inicial + num + 11 + num2 + num3, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 11 + num2 + num3, 5, total, data_number_style)
                ws.write(fila_inicial + num + 11 + num2 + num3, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 11 + num2 + num3, 7,
                         (total / gd[str(ano_actual - x - 1)]) - 1 if gd[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 11 + num2 + num3, 9, total, data_number_style)
                ws.write(fila_inicial + num + 11 + num2 + num3, 10, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 11 + num2 + num3, 11,
                         (total / gd[str(ano_actual - x - 1)]) - 1 if gd[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            num4 = 0
            for num4, account_id in enumerate(config_gasto_servicio_tercero_id.gastos_diversos_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in gdc:
                    if str(account_id.id) in gdc[str(ano_actual - x)]:
                        gdc[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        gdc[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    gdc[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 0, "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 1, account_total, data_number_style)
                    ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 3, account_total / total if total else 0,
                             data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 4, account_total, data_number_style)
                    ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 6, account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 7,
                             (account_total / gdc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gdc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 8, account_total, data_number_style)
                    ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 10, account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 12 + num2 + num3 + num4, 11,
                             (account_total / gdc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gdc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)

            ws.write(fila_inicial + num + 13 + num2 + num3 + num4, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 13 + num2 + num3 + num4, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 13 + num2 + num3 + num4, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 13 + num2 + num3 + num4, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 13 + num2 + num3 + num4, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 0, 'Gastos de tributos', data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.gastos_tributos_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))) * -1
            gt[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 2, total, data_number_style)
                ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 5, total, data_number_style)
                ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 7,
                         (total / gt[str(ano_actual - x - 1)]) - 1 if gt[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 9, total, data_number_style)
                ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 10, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 14 + num2 + num3 + num4, 11,
                         (total / gt[str(ano_actual - x - 1)]) - 1 if gt[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            num5 = 0
            for num5, account_id in enumerate(config_gasto_servicio_tercero_id.gastos_tributos_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in gtc:
                    if str(account_id.id) in gtc[str(ano_actual - x)]:
                        gtc[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        gtc[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    gtc[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 0,
                         "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 1, account_total, data_number_style)
                    ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 3, account_total / total if total else 0,
                             data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 4, account_total, data_number_style)
                    ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 6, account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 7,
                             (account_total / gtc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gtc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 8, account_total, data_number_style)
                    ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 10, account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 15 + num2 + num3 + num4 + num5, 11,
                             (account_total / gtc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gtc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)

            ws.write(fila_inicial + num + 16 + num2 + num3 + num4 + num5, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 16 + num2 + num3 + num4 + num5, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 16 + num2 + num3 + num4 + num5, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 16 + num2 + num3 + num4 + num5, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 16 + num2 + num3 + num4 + num5, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 0, 'Gastos de provisiones', data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.gastos_proviciones_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))) * -1
            gpr[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 2, total, data_number_style)
                ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 5, total, data_number_style)
                ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 7,
                         (total / gpr[str(ano_actual - x - 1)]) - 1 if gpr[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 9, total, data_number_style)
                ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 10, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 17 + num2 + num3 + num4 + num5, 11,
                         (total / gpr[str(ano_actual - x - 1)]) - 1 if gpr[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            num6 = 0
            for num6, account_id in enumerate(config_gasto_servicio_tercero_id.gastos_proviciones_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in gprc:
                    if str(account_id.id) in gprc[str(ano_actual - x)]:
                        gprc[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        gprc[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    gprc[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 0,
                         "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 1, account_total, data_number_style)
                    ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 3,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 4, account_total, data_number_style)
                    ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 6,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 7,
                             (account_total / gprc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gprc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 8, account_total, data_number_style)
                    ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 10,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 18 + num2 + num3 + num4 + num5 + num6, 11,
                             (account_total / gprc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gprc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)

            ws.write(fila_inicial + num + 19 + num2 + num3 + num4 + num5 + num6, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 19 + num2 + num3 + num4 + num5 + num6, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 19 + num2 + num3 + num4 + num5 + num6, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 19 + num2 + num3 + num4 + num5 + num6, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 19 + num2 + num3 + num4 + num5 + num6, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 0, 'Ganancia o Pérdida operativa', data_titulo_style)
            total = gpb[str(ano_actual - x)] + gp[str(ano_actual - x)] + gsppt[str(ano_actual - x)] + gd[str(ano_actual - x)] + gt[str(ano_actual - x)] + gpr[str(ano_actual - x)]
            gpo[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 2, total, data_number_style)
                ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 3, total / gpb[str(ano_actual - x)] if gpb[str(ano_actual - x)] else 0, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 5, total, data_number_style)
                ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 6, total / gpb[str(ano_actual - x)] if gpb[str(ano_actual - x)] else 0, data_porcentaje_style)
                ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 7, (total / gpo[str(ano_actual - x - 1)]) - 1 if gpo[str(ano_actual - x - 1)] else 0, data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 9, total, data_number_style)
                ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 10, total / gpb[str(ano_actual - x)] if gpb[str(ano_actual - x)] else 0, data_porcentaje_style)
                ws.write(fila_inicial + num + 20 + num2 + num3 + num4 + num5 + num6, 11, (total / gpo[str(ano_actual - x - 1)]) - 1 if gpo[str(ano_actual - x - 1)] else 0, data_porcentaje_style)


            ws.write(fila_inicial + num + 21 + num2 + num3 + num4 + num5 + num6, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 21 + num2 + num3 + num4 + num5 + num6, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 21 + num2 + num3 + num4 + num5 + num6, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 21 + num2 + num3 + num4 + num5 + num6, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 21 + num2 + num3 + num4 + num5 + num6, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 0, 'Ingresos diversos', data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.ingresos_diversos_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit')))
            idi[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 2, total, data_number_style)
                ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 5, total, data_number_style)
                ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 7,
                         (total / idi[str(ano_actual - x - 1)]) - 1 if idi[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 9, total, data_number_style)
                ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 10, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 22 + num2 + num3 + num4 + num5 + num6, 11,
                         (total / idi[str(ano_actual - x - 1)]) - 1 if idi[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            num7 = 0
            for num7, account_id in enumerate(config_gasto_servicio_tercero_id.ingresos_diversos_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in idic:
                    if str(account_id.id) in idic[str(ano_actual - x)]:
                        idic[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        idic[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    idic[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 0,
                         "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 1, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 3,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 4, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 6,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 7,
                             (account_total / idic[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             idic[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 8, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 10,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 23 + num2 + num3 + num4 + num5 + num6 + num7, 11,
                             (account_total / idic[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             idic[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)


            ws.write(fila_inicial + num + 24 + num2 + num3 + num4 + num5 + num6 + num7, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 24 + num2 + num3 + num4 + num5 + num6 + num7, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 24 + num2 + num3 + num4 + num5 + num6 + num7, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 24 + num2 + num3 + num4 + num5 + num6 + num7, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 24 + num2 + num3 + num4 + num5 + num6 + num7, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 0, 'Gastos Financieros',
                     data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.gastos_financieros_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit'))) * -1
            gf[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 2, total, data_number_style)
                ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 5, total, data_number_style)
                ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 7,
                         (total / gf[str(ano_actual - x - 1)]) - 1 if gf[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 9, total, data_number_style)
                ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 10, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 25 + num2 + num3 + num4 + num5 + num6 + num7, 11,
                         (total / gf[str(ano_actual - x - 1)]) - 1 if gf[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            num8 = 0
            for num8, account_id in enumerate(config_gasto_servicio_tercero_id.gastos_financieros_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in gfc:
                    if str(account_id.id) in gfc[str(ano_actual - x)]:
                        gfc[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        gfc[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    gfc[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 0,
                         "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 1, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 3,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 4, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 6,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 7,
                             (account_total / gfc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gfc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 8, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 10,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 26 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 11,
                             (account_total / gfc[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             gfc[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)


            ws.write(fila_inicial + num + 27 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 3, '', data_separacion_style)
            ws.write(fila_inicial + num + 27 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 6, '', data_separacion_style)
            ws.write(fila_inicial + num + 27 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 7, '', data_separacion_style)
            ws.write(fila_inicial + num + 27 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 10, '', data_separacion_style)
            ws.write(fila_inicial + num + 27 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 11, '', data_separacion_style)
            ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 0, 'Ingresos Financieros',
                     data_titulo_style)
            move_line_ids = self.env['account.move.line'].search([
                ('account_id', 'in', config_gasto_servicio_tercero_id.ingresos_financieros_ids.ids),
                ('date', '>=', '{0}-01-01'.format(ano_actual - x)),
                ('date', '<=', '{0}-12-31'.format(ano_actual - x)),
            ])
            total = (sum(move_line_ids.mapped('debit')) + sum(move_line_ids.mapped('credit')))
            ifi[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 2, total, data_number_style)
                ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 3, 1, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 5, total, data_number_style)
                ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 6, 1, data_porcentaje_style)
                ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 7,
                         (total / ifi[str(ano_actual - x - 1)]) - 1 if ifi[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 9, total, data_number_style)
                ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 10, 1,
                         data_porcentaje_style)
                ws.write(fila_inicial + num + 28 + num2 + num3 + num4 + num5 + num6 + num7 + num8, 11,
                         (total / ifi[str(ano_actual - x - 1)]) - 1 if ifi[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            num9 = 0
            for num9, account_id in enumerate(config_gasto_servicio_tercero_id.ingresos_financieros_ids):
                account_move_line_ids = move_line_ids.filtered(lambda y: y.account_id.id == account_id.id)
                account_total = sum(account_move_line_ids.mapped('debit')) + sum(account_move_line_ids.mapped('credit'))
                if str(ano_actual - x) in ific:
                    if str(account_id.id) in ific[str(ano_actual - x)]:
                        ific[str(ano_actual - x)][str(account_id.id)] += account_total
                    else:
                        ific[str(ano_actual - x)][str(account_id.id)] = account_total
                else:
                    ific[str(ano_actual - x)] = {str(account_id.id): account_total}
                ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 0,
                         "{0} - {1}".format(account_id.code, account_id.name))
                if x == 2:
                    ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 1, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 3,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                elif x == 1:
                    ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 4, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 6,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 7,
                             (account_total / ific[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             ific[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)
                else:
                    ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 8, account_total,
                             data_number_style)
                    ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 10,
                             account_total / total if total else 0,
                             data_porcentaje_style)
                    ws.write(fila_inicial + num + 29 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 11,
                             (account_total / ific[str(ano_actual - x - 1)][str(account_id.id)]) - 1 if
                             ific[str(ano_actual - x - 1)][str(account_id.id)] else 0, data_porcentaje_style)


            ws.write(fila_inicial + num + 30 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 3, '',
                     data_separacion_style)
            ws.write(fila_inicial + num + 30 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 6, '',
                     data_separacion_style)
            ws.write(fila_inicial + num + 30 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 7, '',
                     data_separacion_style)
            ws.write(fila_inicial + num + 30 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 10, '',
                     data_separacion_style)
            ws.write(fila_inicial + num + 30 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 11, '',
                     data_separacion_style)
            ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 0,
                     'Ganancia o Pérdida antes de ajustes e impuestos', data_titulo_style)
            total = gpo[str(ano_actual - x)] + idi[str(ano_actual - x)] + gf[str(ano_actual - x)] + ifi[str(ano_actual - x)]
            gpaai[str(ano_actual - x)] = total
            if x == 2:
                ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 2, total, data_number_style)
                ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 3,
                         total / gpb[str(ano_actual - x)] if gpb[str(ano_actual - x)] else 0, data_porcentaje_style)
            elif x == 1:
                ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 5, total, data_number_style)
                ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 6,
                         total / gpb[str(ano_actual - x)] if gpb[str(ano_actual - x)] else 0, data_porcentaje_style)
                ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 7,
                         (total / gpaai[str(ano_actual - x - 1)]) - 1 if gpaai[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)
            else:
                ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 9, total, data_number_style)
                ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 10,
                         total / gpb[str(ano_actual - x)] if gpb[str(ano_actual - x)] else 0, data_porcentaje_style)
                ws.write(fila_inicial + num + 31 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9, 11,
                         (total / gpaai[str(ano_actual - x - 1)]) - 1 if gpaai[str(ano_actual - x - 1)] else 0,
                         data_porcentaje_style)

        ws.set_column('A:A', 45)
        ws.set_column('B:L', 16)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Resultados_integrales_comparativos'

            if temporal_id:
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