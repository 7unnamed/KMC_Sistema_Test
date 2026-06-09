from odoo import models


class ProjectProjectXlsx(models.AbstractModel):
    _name = 'report.estado_proyecto_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = "Reporte Estado de Proyecto excel"

    def generate_xlsx_report(self, workbook, data, sale):
        for obj in sale:
            sheet = workbook.add_worksheet(obj.name)
            bold = workbook.add_format({'bold': True})
            date_format = workbook.add_format({'num_format': 'dd/mm/yy'})
            align_center = workbook.add_format({'align': 'center'})
            align_center_b = workbook.add_format({'align': 'center', 'bold': True})
            format2 = workbook.add_format({'font_size': 12, 'bold': True, 'color': '#FEFEFF', 'bg_color': '#338BFF'})
            number_format = workbook.add_format({'num_format': '#,##0.00'})
            number_format2 = workbook.add_format({'num_format': '#,##0.00','font_size': 12, 'bold': True, 'color': '#FEFEFF', 'bg_color': '#338BFF'})
            row = 1
            col = 1
            sheet.merge_range(row, col, row, col + 6, 'PROYECTO', align_center_b)
            row += 2
            col = 1
            sheet.write(row, col, obj.name, bold)
            row += 2
            sheet.write(row, col, 'CLIENTE', bold)
            col += 1
            sheet.write(row, col, obj.partner_id.name)
            row = 6
            col = 6
            sheet.write(row, col, 'RESPONSABLE', bold)
            col += 1
            sheet.write(row, col, obj.user_id.name)
            row += 1
            col -= 1
            sheet.write(row, col, 'FECHA INICIO', bold)
            col += 1
            sheet.write(row, col, obj.date_start, date_format)
            row += 1
            col -= 1
            sheet.write(row, col, 'FECHA FIN', bold)
            col += 1
            sheet.write(row, col, obj.date, date_format)

            if obj.ids_project_line:
                row += 1
                col = 1
                sheet.write(row, col, 'PARTIDA', format2)
                col += 1
                sheet.write(row, col, 'CENTRO DE COSTO', format2)
                col += 1
                sheet.write(row, col, 'PRESUPUESTO', format2)
                col += 1
                sheet.write(row, col, 'PRESUPUESTO ADICIONAL', format2)
                col += 1
                sheet.write(row, col, 'MARGEN', format2)
                col += 1
                sheet.write(row, col, 'MARGEN MONTO', format2)
                col += 1
                sheet.write(row, col, 'TOTAL', format2)
                row = 10
                col = 1
                vals = []
                for i in obj.ids_project_line:
                    vals.append({
                        'partida': i.partida.code,
                        'nombre_partida': i.partida.name,
                        'presupuesto': i.presupuesto,
                        'adicional': i.presupuesto_adicional,
                        'margen': i.margen_esperado,
                        'margen_monto': i.margen_monto,
                        'total': i.total
                    })
                for val in vals:
                       sheet.write(row, col    , val['partida'])
                       sheet.write(row, col + 1, val['nombre_partida'])
                       sheet.write(row, col + 2, val['presupuesto'],number_format)
                       sheet.write(row, col + 3, val['adicional'],number_format)
                       sheet.write(row, col + 4, val['margen'],number_format)
                       sheet.write(row, col + 5, val['margen_monto'],number_format)
                       sheet.write(row, col + 6, val['total'],number_format)
                       row += 1
                row += 1
                col = 1
                sheet.write(row, col, 'TOTAL', format2)
                col += 1
                sheet.write(row, col, ' ', format2)
                col += 1
                sheet.write(row, col, obj.prj_presupuesto, number_format2)
                col += 1
                sheet.write(row, col, obj.prj_presupuesto_adicional, number_format2)
                col += 1
                sheet.write(row, col, ' ', format2)
                col += 1
                sheet.write(row, col, obj.prj_margen_monto, number_format2)
                col += 1
                sheet.write(row, col, obj.prj_total, number_format2)



                    
                    