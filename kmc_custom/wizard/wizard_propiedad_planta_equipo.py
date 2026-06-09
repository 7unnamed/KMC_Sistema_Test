# -*- coding: utf-8 -*-

import io
import xlsxwriter
import calendar
import base64

from datetime import datetime

from odoo import api, models, fields
from odoo.exceptions import UserError

MESES = {
    1: 'enero',
    2: 'febrero',
    3: 'marzo',
    4: 'abril',
    5: 'mayo',
    6: 'junio',
    7: 'julio',
    8: 'agosto',
    9: 'setiembre',
    10: 'octubre',
    11: 'noviembre',
    12: 'diciembre',
}


class WizardPropiedadPlantaEquipo(models.TransientModel):
    _name = "wizard.propiedad.planta.equipo"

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

        titulo1_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 12,
            'bold': True,
            'underline': 1,
            'align': 'center',
            'valign': 'vcenter',
        })
        titulo2_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 12,
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
        })
        titulo3_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 11,
            'align': 'center',
            'valign': 'vcenter',
        })
        titulo4_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 12,
            'align': 'center',
            'valign': 'vcenter',
        })
        cabecera_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'border': 1,
            'bg_color': '#EDEDED',
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
        })
        data_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
        })
        data_num_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'num_format': '#,##0.00;-#,##0.00',
        })
        tot_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bold': True,
        })
        tot_num_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'num_format': '#,##0.00;-#,##0.00',
            'bold': True,
            'top': 1,
        })

        fch_actual = fields.Date.context_today(self)
        if int(self.ano_id.name) < fch_actual.year:
            titulo3 = 'AL 31 DE DICIEMBRE DEL {0}'.format(self.ano_id.name)
        else:
            mes = fch_actual.month
            ano = fch_actual.year
            titulo3 = 'AL {0} DE {1} DEL {2}'.format(
                calendar.monthrange(ano, mes)[1],
                MESES[mes],
                ano,
            )

        ws.merge_range('B2:G2', 'ANEXO N°06', titulo1_style)
        ws.merge_range('B3:G3', 'PROPIEDAD, PLANTA Y EQUIPO', titulo2_style)
        ws.merge_range('B4:G4', titulo3, titulo3_style)
        ws.merge_range('B7:G7', 'Movimiento del activo fijo {0}'.format(self.ano_id.name), titulo4_style)

        ws.merge_range('B8:B9', 'Categoría', cabecera_style)
        ws.write(7, 2, 'Activo', cabecera_style)
        ws.write(8, 2, 'Tot. costo', cabecera_style)
        ws.merge_range('D8:F8', 'Depreciación', cabecera_style)
        ws.write(8, 3, 'Saldo inicial', cabecera_style)
        ws.write(8, 4, 'Del año', cabecera_style)
        ws.write(8, 5, 'Saldo final', cabecera_style)
        ws.merge_range('G8:G9', 'Valor neto', cabecera_style)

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
        tot_tot_dep_costo = 0
        tot_tot_saldo_inicial = 0
        tot_tot_del_ano = 0
        tot_tot_saldo_final = 0
        tot_tot_valor_neto = 0
        num = 0
        category_ids = product_tmpl_ids.categ_id
        for category_id in category_ids:
            dep_line_ids = product_tmpl_ids.filtered(
                lambda o: o.categ_id == category_id
            ).dep_line_ids.filtered(
                lambda o: '-{0}'.format(self.ano_id.name) in o.fecha
            )
            tot_dep_costo = 0
            tot_saldo_inicial = 0
            tot_del_ano = 0
            tot_saldo_final = 0
            tot_valor_neto = 0
            product_ids = dep_line_ids.product_tmpl_id
            for product_id in product_ids:
                tot_dep_costo += product_id.dep_costo
                dep_line_prod_ids = dep_line_ids.filtered(
                    lambda o: o.product_tmpl_id == product_id
                ).sorted('id')
                depreciacion_ano = sum(dep_line_prod_ids.mapped('depreciacion'))
                tot_del_ano += depreciacion_ano
                if dep_line_prod_ids:
                    dep_line_prod_id = dep_line_prod_ids[0]
                    saldo_inicial = dep_line_prod_id.acumulada - dep_line_prod_id.depreciacion
                    tot_saldo_inicial += saldo_inicial
                    saldo_final = saldo_inicial + depreciacion_ano
                    tot_saldo_final += saldo_final
                    valor_neto = product_id.dep_costo - saldo_inicial - depreciacion_ano
                    tot_valor_neto += valor_neto
            tot_tot_dep_costo += tot_dep_costo
            tot_tot_saldo_inicial += tot_saldo_inicial
            tot_tot_del_ano += tot_del_ano
            tot_tot_saldo_final += tot_saldo_final
            tot_tot_valor_neto += tot_valor_neto
            if tot_del_ano:
                ws.write(9 + num, 1, category_id.name, data_style)
                ws.write(9 + num, 2, tot_dep_costo, data_num_style)
                ws.write(9 + num, 3, tot_saldo_inicial, data_num_style)
                ws.write(9 + num, 4, tot_del_ano, data_num_style)
                ws.write(9 + num, 5, tot_saldo_final, data_num_style)
                ws.write(9 + num, 6, tot_valor_neto, data_num_style)
                num += 1

        ws.write(9 + num, 1, 'Suma total', tot_style)
        ws.write(9 + num, 2, tot_tot_dep_costo, tot_num_style)
        ws.write(9 + num, 3, tot_tot_saldo_inicial, tot_num_style)
        ws.write(9 + num, 4, tot_tot_del_ano, tot_num_style)
        ws.write(9 + num, 5, tot_tot_saldo_final, tot_num_style)
        ws.write(9 + num, 6, tot_tot_valor_neto, tot_num_style)

        ws.set_column('A:A', 6)
        ws.set_column('B:B', 27)
        ws.set_column('C:G', 13)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = 'Anexo 6 - {0}'.format(self.ano_id.name)

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.propiedad.planta.equipo'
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
