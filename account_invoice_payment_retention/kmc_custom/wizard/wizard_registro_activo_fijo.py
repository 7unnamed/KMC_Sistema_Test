# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardRegistroActivoFijo(models.TransientModel):
    _name = "wizard.registro.activo.fijo"

    def _default_ano(self):
        ano_actual = fields.Datetime.now().year
        ano_id = self.env['ano'].search([
            ('name', '=', str(ano_actual))
        ])
        if not ano_id:
            for x in range(-1, 2):
                ano = str(ano_actual + x)
                nuevo_ano_id = self.env['ano'].search([
                    ('name', '=', ano)
                ])
                if not nuevo_ano_id:
                    nuevo_ano_id = self.env['ano'].create({
                        'name': ano,
                    })
                    if not ano_id and ano_actual == int(ano):
                        ano_id = nuevo_ano_id
        return ano_id

    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )
    filecontent = fields.Binary(string='Archivo')

    def generar_reporte(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        negrita_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bold': True,
        })
        subrayado_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'underline': 1,
        })
        cabecera_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'border': 1,
            'bg_color': '#FFFFBD',
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
        })
        data_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
        })
        fch_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'num_format': 'dd/mm/yyyy',
        })
        num_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'num_format': '#,##0.00;-#,##0.00',
        })
        por_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'num_format': '0%',
        })
        final_num_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bottom': 1,
            'num_format': '#,##0.00;-#,##0.00',
        })
        final_por_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'num_format': '0%',
            'bottom': 1,
        })
        pie_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'top': 1,
            'bottom': 1,
            'bg_color': '#FFFFBD',
            'align': 'center',
            'bold': True,
            'num_format': '#,##0.00;-#,##0.00',
        })
        pie_inicial_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'top': 1,
            'bottom': 1,
            'left': 1,
            'bg_color': '#FFFFBD',
            'bold': True,
        })
        pie_final_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'top': 1,
            'bottom': 1,
            'right': 1,
            'bg_color': '#FFFFBD',
            'align': 'center',
            'bold': True,
            'num_format': '#,##0.00;-#,##0.00',
        })

        ws.write(0, 1, '{0}'.format(self.env.company.name), negrita_style)
        ws.write(1, 1, 'RUC: {0}'.format(self.env.company.vat), negrita_style)
        ws.write(3, 1, 'Registro de activos fijos', subrayado_style)
        ws.write(4, 1, 'Ejercicio {0}'.format(self.ano_id.name), data_style)
        ws.write(5, 1, 'Normas relacionadas: Nic 16 Propiedad, planta y equipo - Ley del I.Renta Art.38 al 43 // Otras normas: NIC 1, NIC 8, NIC 17, NIC 23 y NIC 36.', data_style)

        ws.merge_range('B8:B10', 'Nº', cabecera_style)
        ws.merge_range('C8:C10', 'CUENTA DEL ACTIVO', cabecera_style)
        ws.merge_range('D8:G8', 'DATOS DEL ACTIVO', cabecera_style)
        ws.merge_range('D9:D10', 'Descripción', cabecera_style)
        ws.merge_range('E9:E10', 'Marca', cabecera_style)
        ws.merge_range('F9:F10', 'Modelo / placa / año', cabecera_style)
        ws.merge_range('G9:G10', 'Área', cabecera_style)
        ws.merge_range('H8:I8', 'FECHA', cabecera_style)
        ws.merge_range('H9:H10', 'Adquisición', cabecera_style)
        ws.merge_range('I9:I10', 'Activación', cabecera_style)
        ws.merge_range('J8:Z8', 'D     E     P     R     E     C     I     A     C      I     Ó     N', cabecera_style)
        ws.merge_range('J9:J10', 'Tasa', cabecera_style)
        ws.merge_range('K9:K10', 'Costo total', cabecera_style)
        ws.merge_range('L9:L10', 'Saldo inicial', cabecera_style)
        ws.merge_range('M9:X9', '{0}'.format(self.ano_id.name), cabecera_style)
        ws.write(9, 12, 'Ene', cabecera_style)
        ws.write(9, 13, 'Feb', cabecera_style)
        ws.write(9, 14, 'Mar', cabecera_style)
        ws.write(9, 15, 'Abr', cabecera_style)
        ws.write(9, 16, 'May', cabecera_style)
        ws.write(9, 17, 'Jun', cabecera_style)
        ws.write(9, 18, 'Jul', cabecera_style)
        ws.write(9, 19, 'Ago', cabecera_style)
        ws.write(9, 20, 'Set', cabecera_style)
        ws.write(9, 21, 'Oct', cabecera_style)
        ws.write(9, 22, 'Nov', cabecera_style)
        ws.write(9, 23, 'Dic', cabecera_style)
        ws.merge_range('Y9:Y10', 'Total', cabecera_style)
        ws.merge_range('Z9:Z10', 'Deprec. acumulada', cabecera_style)
        ws.merge_range('AA8:AA10', 'Valor neto', cabecera_style)

        category_ids = self.env['product.category'].search([
            ('depreciacion', '=', True)
        ])
        product_tmpl_ids = self.env['product.template'].search([
            ('categ_id', 'in', category_ids.ids),
            ('dep_tasa', '>', 0),
            ('dep_costo', '>', 0),
            ('dep_fch_adquisicion', '!=', False),
            ('dep_line_ids', '!=', False),
        ])
        category_ids = product_tmpl_ids.categ_id
        linea = -1
        tot_costo_x_cat = 0
        tot_saldo_inicial_x_cat = 0
        tot_tot_dep_x_cat = 0
        tot_acumulada_x_cat = 0
        tot_neto_x_cat = 0
        for category_id in category_ids:
            contador_linea_producto = 1
            costo_x_cat = 0
            saldo_inicial_x_cat = 0
            tot_dep_x_cat = 0
            acumulada_x_cat = 0
            neto_x_cat = 0
            product_tmpl_filtrado_ids = product_tmpl_ids.filtered(
                lambda o: o.categ_id == category_id
            )
            if product_tmpl_filtrado_ids:
                categoria_impresa = False
                for num, product_tmpl_filtrado_id in enumerate(product_tmpl_filtrado_ids):
                    product_tmpl_filtrado_ano_ids = product_tmpl_filtrado_id.dep_line_ids.filtered(
                        lambda o: '-{0}'.format(self.ano_id.name) in o.fecha
                    )
                    if product_tmpl_filtrado_ano_ids:
                        if not categoria_impresa:
                            linea += 1
                            ws.write(10 + linea, 1, category_id.name, subrayado_style)
                            categoria_impresa = True
                        linea += 1
                        tot_dep = 0
                        ultimo_product_tmpl_filtrado_ano_id = product_tmpl_filtrado_ano_ids.sorted(
                            lambda o: o.id, reverse=True
                        )[0]
                        costo_x_cat += product_tmpl_filtrado_id.dep_costo
                        saldo_inicial_x_cat += ultimo_product_tmpl_filtrado_ano_id.saldo_inicial
                        ws.write(10 + linea, 1, contador_linea_producto, data_style)
                        ws.write(10 + linea, 2, product_tmpl_filtrado_id.property_account_expense_id.code if product_tmpl_filtrado_id.property_account_expense_id else '', data_style)
                        ws.write(10 + linea, 3, product_tmpl_filtrado_id.name, data_style)
                        ws.write(10 + linea, 4, product_tmpl_filtrado_id.dep_marca if product_tmpl_filtrado_id.dep_marca else '', data_style)
                        ws.write(10 + linea, 5, product_tmpl_filtrado_id.dep_modelo if product_tmpl_filtrado_id.dep_modelo else '', data_style)
                        ws.write(10 + linea, 6, product_tmpl_filtrado_id.dep_area if product_tmpl_filtrado_id.dep_area else '', data_style)
                        ws.write(10 + linea, 7, product_tmpl_filtrado_id.dep_fch_adquisicion if product_tmpl_filtrado_id.dep_fch_adquisicion else '', fch_style)
                        ws.write(10 + linea, 8, product_tmpl_filtrado_id.dep_fch_activacion if product_tmpl_filtrado_id.dep_fch_activacion else '', fch_style)

                        if len(product_tmpl_filtrado_ids) == num + 1:
                            ws.write(10 + linea, 9, product_tmpl_filtrado_id.dep_tasa / 100, final_por_style)
                            ws.write(10 + linea, 10, product_tmpl_filtrado_id.dep_costo, final_num_style)
                            ws.write(10 + linea, 11, ultimo_product_tmpl_filtrado_ano_id.saldo_inicial, final_num_style)
                            for x in range(1, 13):
                                mes_product_tmpl_filtrado_ano_id = product_tmpl_filtrado_ano_ids.filtered(
                                    lambda o: '{0:02d}-'.format(x) in o.fecha
                                )
                                if mes_product_tmpl_filtrado_ano_id:
                                    ws.write(10 + linea, 11 + x, mes_product_tmpl_filtrado_ano_id.depreciacion, final_num_style)
                                    tot_dep += mes_product_tmpl_filtrado_ano_id.depreciacion
                                else:
                                    ws.write(10 + linea, 11 + x, '', final_num_style)
                            ws.write(10 + linea, 24, tot_dep, final_num_style)
                            tot_dep_x_cat += tot_dep
                            ws.write(10 + linea, 25, ultimo_product_tmpl_filtrado_ano_id.acumulada, final_num_style)
                            acumulada_x_cat += ultimo_product_tmpl_filtrado_ano_id.acumulada
                            ws.write(10 + linea, 26, ultimo_product_tmpl_filtrado_ano_id.neto, final_num_style)
                            neto_x_cat += ultimo_product_tmpl_filtrado_ano_id.neto

                            linea += 1
                            ws.write(10 + linea, 10, costo_x_cat, num_style)
                            ws.write(10 + linea, 11, saldo_inicial_x_cat, num_style)
                            ws.write(10 + linea, 24, tot_dep_x_cat, num_style)
                            ws.write(10 + linea, 25, acumulada_x_cat, num_style)
                            ws.write(10 + linea, 26, neto_x_cat, num_style)
                            linea += 1
                        else:
                            ws.write(10 + linea, 9, product_tmpl_filtrado_id.dep_tasa / 100, por_style)
                            ws.write(10 + linea, 10, product_tmpl_filtrado_id.dep_costo, num_style)
                            ws.write(10 + linea, 11, ultimo_product_tmpl_filtrado_ano_id.saldo_inicial, num_style)
                            for x in range(1, 13):
                                mes_product_tmpl_filtrado_ano_id = product_tmpl_filtrado_ano_ids.filtered(
                                    lambda o: '{0:02d}-'.format(x) in o.fecha
                                )
                                if mes_product_tmpl_filtrado_ano_id:
                                    ws.write(10 + linea, 11 + x, mes_product_tmpl_filtrado_ano_id.depreciacion, num_style)
                                    tot_dep += mes_product_tmpl_filtrado_ano_id.depreciacion
                                else:
                                    ws.write(10 + linea, 11 + x, '', num_style)
                            ws.write(10 + linea, 24, tot_dep, num_style)
                            tot_dep_x_cat += tot_dep
                            ws.write(10 + linea, 25, ultimo_product_tmpl_filtrado_ano_id.acumulada, num_style)
                            acumulada_x_cat += ultimo_product_tmpl_filtrado_ano_id.acumulada
                            ws.write(10 + linea, 26, ultimo_product_tmpl_filtrado_ano_id.neto, num_style)
                            neto_x_cat += ultimo_product_tmpl_filtrado_ano_id.neto

                        tot_costo_x_cat += product_tmpl_filtrado_id.dep_costo
                        tot_saldo_inicial_x_cat += ultimo_product_tmpl_filtrado_ano_id.saldo_inicial
                        tot_tot_dep_x_cat += tot_dep
                        tot_acumulada_x_cat += ultimo_product_tmpl_filtrado_ano_id.acumulada
                        tot_neto_x_cat += ultimo_product_tmpl_filtrado_ano_id.neto

        linea += 1
        ws.write(10 + linea, 7, 'SUMA TOTAL', pie_inicial_style)
        ws.write(10 + linea, 8, '', pie_style)
        ws.write(10 + linea, 9, '', pie_style)
        ws.write(10 + linea, 10, tot_costo_x_cat, pie_style)
        ws.write(10 + linea, 11, tot_saldo_inicial_x_cat, pie_style)
        ws.write(10 + linea, 12, '', pie_style)
        ws.write(10 + linea, 13, '', pie_style)
        ws.write(10 + linea, 14, '', pie_style)
        ws.write(10 + linea, 15, '', pie_style)
        ws.write(10 + linea, 16, '', pie_style)
        ws.write(10 + linea, 17, '', pie_style)
        ws.write(10 + linea, 18, '', pie_style)
        ws.write(10 + linea, 19, '', pie_style)
        ws.write(10 + linea, 20, '', pie_style)
        ws.write(10 + linea, 21, '', pie_style)
        ws.write(10 + linea, 22, '', pie_style)
        ws.write(10 + linea, 23, '', pie_style)
        ws.write(10 + linea, 24, tot_tot_dep_x_cat, pie_style)
        ws.write(10 + linea, 25, tot_acumulada_x_cat, pie_style)
        ws.write(10 + linea, 26, tot_neto_x_cat, pie_final_style)

        ws.set_column('A:A', 1)
        ws.set_column('B:B', 4)
        ws.set_column('C:C', 10)
        ws.set_column('D:D', 26)
        ws.set_column('E:I', 12)
        ws.set_column('J:J', 5)
        ws.set_column('K:L', 14)
        ws.set_column('M:X', 7)
        ws.set_column('Y:AA', 14)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = 'Registro de activos fijos {0}'.format(self.ano_id.name)

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.registro.activo.fijo'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')
