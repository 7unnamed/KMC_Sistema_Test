# -*- coding:utf-8 -*-

from odoo import models, fields


class ProjectProjectXlsx(models.AbstractModel):
    _name = 'report.situacion_proyecto_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = "Reporte Situacion de Proyecto excel"

    def generate_xlsx_report(self, workbook, data, sale):
        date_format = workbook.add_format({
            'num_format': 'dd/mm/yy',
            'align': 'left',
        })
        align_center_b = workbook.add_format({
            'align': 'center',
            'font_size': 15,
            'bold': True,
        })
        format2 = workbook.add_format({
            'font_size': 12,
            'bold': True,
            'color': '#FEFEFF',
            'bg_color': '#338BFF',
        })
        format_total_number = workbook.add_format({
            'font_size': 12,
            'bold': True,
            'color': '#FEFEFF',
            'bg_color': '#338BFF',
            'num_format': '#,##0.00',
        })
        number_format = workbook.add_format({
            'num_format': '#,##0.00',
        })
        format_ingresos = workbook.add_format({
            'font_size': 12,
            'bold': True,
            'bg_color': '#5295D2',
        })
        format_costos = workbook.add_format({
            'font_size': 12,
            'bold': True,
            'bg_color': '#FF7575',
        })
        format_resultados = workbook.add_format({
            'font_size': 12,
            'bold': True,
            'bg_color': '#66FF66',
        })
        bold = workbook.add_format({
            'bold': True,
        })

        for obj in sale:
            sheet = workbook.add_worksheet(obj.name)

            sheet.merge_range(1, 1, 1, 9, 'ESTADO DE PROYECTO', align_center_b)
            sheet.write(3, 1, obj.name, bold)
            sheet.write(3, 8, 'CENTRO DE COSTO', bold)
            sheet.write(3, 9, obj.analytic_account_id)
            sheet.write(5, 1, 'CLIENTE', bold)
            sheet.write(5, 2, obj.partner_id)
            sheet.write(5, 8, 'FECHA INICIO', bold)
            sheet.write(5, 9, obj.prj_date_start if obj.prj_date_start else '', date_format)
            sheet.write(6, 1, 'FECHA', bold)
            sheet.write(6, 2, fields.Date.context_today(self), date_format)
            sheet.write(6, 8, 'FECHA FIN', bold)
            sheet.write(6, 9, obj.prj_date if obj.prj_date else '', date_format)

            if obj.ids_project_line0:
                row = 9
                col = 1
                sheet.write(row, col, 'COD', format2)
                col += 1
                sheet.write(row, col, 'PARTIDA', format2)
                col += 1
                sheet.write(row, col, 'TOTAL PRESUPUESTO', format_ingresos)
                col += 1
                sheet.write(row, col, 'COSTOS ACUM', format_costos)
                col += 1
                sheet.write(row, col, 'COSTOS ADIC', format_costos)
                col += 1
                sheet.write(row, col, 'COSTO DE REPRO', format_costos)
                col += 1
                sheet.write(row, col, 'TOTAL COSTOS EJEC', format_costos)
                col += 1
                sheet.write(row, col, 'UTIL.POR PARTIDA', format_resultados)
                col += 1
                sheet.write(row, col, '% UTILIDAD', format_resultados)
                row = 10
                col = 1
                vals = []
                for i in obj.ids_project_line0:
                    vals.append({
                        'partida': i.partida,
                        'nombre_partida': i.partida_name,
                        'total_ppto': i.total_ppto,
                        'costo_acumulado_regular': i.costo_acumulado_regular,
                        'costo_acumulado_adicional': i.costo_acumulado_adicional,
                        'costo_acumulado_reproceso': i.costo_acumulado_reproceso,
                        'total_costos_ejecutados': i.total_costos_ejecutados,
                        'utilidad_por_partida': i.utilidad_por_partida,
                        'por_utilidad': (float(i.utilidad_por_partida) / float(i.total_ppto)) if float(i.total_ppto) else 0,
                    })
                total_ppto = 0
                costo_acumulado_regular = 0
                costo_acumulado_adicional = 0
                costo_acumulado_reproceso = 0
                total_costos_ejecutados = 0
                utilidad_por_partida = 0
                for val in vals:
                    total_ppto += val['total_ppto']
                    costo_acumulado_regular += val['costo_acumulado_regular']
                    costo_acumulado_adicional += val['costo_acumulado_adicional']
                    costo_acumulado_reproceso += val['costo_acumulado_reproceso']
                    total_costos_ejecutados += val['total_costos_ejecutados']
                    utilidad_por_partida += val['utilidad_por_partida']
                    sheet.write(row, col, val['partida'])
                    sheet.write(row, col + 1, val['nombre_partida'])
                    sheet.write(row, col + 2, val['total_ppto'],number_format)
                    sheet.write(row, col + 3, val['costo_acumulado_regular'],number_format)
                    sheet.write(row, col + 4, val['costo_acumulado_adicional'],number_format)
                    sheet.write(row, col + 5, val['costo_acumulado_reproceso'],number_format)
                    sheet.write(row, col + 6, val['total_costos_ejecutados'],number_format)
                    sheet.write(row, col + 7, val['utilidad_por_partida'],number_format)
                    sheet.write(row, col + 8, val['por_utilidad'],number_format)
                    row += 1
                row += 1
                total_por_utilidad = (utilidad_por_partida / total_ppto) if total_ppto else 0
                sheet.merge_range(row, 1, row, 2, 'TOTAL', format2)
                sheet.write(row, 3, total_ppto, format_total_number)
                sheet.write(row, 4, costo_acumulado_regular, format_total_number)
                sheet.write(row, 5, costo_acumulado_adicional, format_total_number)
                sheet.write(row, 6, costo_acumulado_reproceso, format_total_number)
                sheet.write(row, 7, total_costos_ejecutados, format_total_number)
                sheet.write(row, 8, utilidad_por_partida, format_total_number)
                sheet.write(row, 9, total_por_utilidad, format_total_number)

                sheet.set_column('B:B', 14)
                sheet.set_column('C:C', 35)
                sheet.set_column('D:J', 22)
