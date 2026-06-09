# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import math

from odoo import api, models, fields
from odoo.exceptions import UserError


class UtilidadExcelWizard(models.TransientModel):
    _name = "utilidad.excel.wizard"
    _description = "Utilidades Excel Wizard"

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

    def liquidar(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Utilidades')

        titulo_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 18,
            'bold': True,
            'underline': 1,
            'align': 'center',
        })
        sub_titulo_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 16,
            'bold': True,
            'align': 'center',
        })
        base_izquierda_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'left': 1,
            'top': 1,
            'bg_color': '#C6E0B4',
        })
        base_style = wb.add_format({
            'top': 1,
            'bg_color': '#C6E0B4',
        })
        base_derecha_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'right': 1,
            'top': 1,
            'num_format': '#,##0.00',
            'bg_color': '#C6E0B4',
        })
        tasa_izquierda_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'left': 1,
            'bottom': 1,
        })
        tasa_style = wb.add_format({
            'bottom': 1,
        })
        tasa_derecha_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'right': 1,
            'bottom': 1,
            'num_format': '#,##0.00',
        })
        factor_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'right': 1,
            'top': 1,
            'left': 1,
            'align': 'center',
            'bg_color': '#C6E0B4',
        })
        base_dias_izquierda_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'left': 1,
            'top': 1,
        })
        base_dias_style = wb.add_format({
            'top': 1,
        })
        base_dias_calculo_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'top': 1,
            'num_format': '#,##0.00',
        })
        base_dias_factor_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'right': 1,
            'top': 1,
            'num_format': '#,##0.0000',
        })
        base_rem_calculo_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bottom': 1,
            'num_format': '#,##0.00',
        })
        base_rem_derecha_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bottom': 1,
            'right': 1,
            'num_format': '#,##0.0000',
        })
        tot_calculo_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bottom': 6,
            'num_format': '#,##0.00',
        })
        cabecera_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'border': 1,
            'bg_color': '#C6E0B4',
            'align': 'center',
        })
        general_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'border': 1,
        })
        num_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'border': 1,
            'num_format': '#,##0.00',
        })
        por_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'border': 1,
            'num_format': '0.00%',
        })
        total_texto_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 11,
            'border': 1,
            'bold': True,
            'align': 'center',
        })
        total_num_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 11,
            'border': 1,
            'bold': True,
            'num_format': '#,##0.00',
        })

        ws.merge_range('A2:M2', 'CÁLCULO DE DISTRIBUCIÓN DE UTILIDADES', titulo_style)
        ws.merge_range('A3:M3', 'Ejercicio {0}'.format(self.ano_id.name), sub_titulo_style)

        utilidad_cuadro_id = self.env['utilidad.cuadro'].search([
            ('ano_id', '=', self.ano_id.id)
        ])
        if not utilidad_cuadro_id:
            raise UserError('No existe un cuadro de utilidades para el año seleccionado')
        base = utilidad_cuadro_id.base
        tasa = utilidad_cuadro_id.tasa
        tasa_decimal = self.my_round(tasa / 100, 2)
        payslip_ids = self.env['hr.payslip'].search([
            ('date_to', '>=', '{0}-01-01'.format(self.ano_id.name)),
            ('date_to', '<=', '{0}-12-31'.format(self.ano_id.name)),
        ])
        employee_ids = payslip_ids.employee_id.sorted(lambda o: o.name)

        ws.write(4, 0, 'Base para cálculo de participaciones', base_izquierda_style)
        ws.write(4, 1, '', base_style)
        ws.write(4, 2, '', base_style)
        ws.write(4, 3, '', base_style)
        ws.write(4, 4, '', base_style)
        ws.write(4, 5, base, base_derecha_style)

        ws.write(5, 0, 'Tasa de distribución - {0:.2f}%'.format(tasa), tasa_izquierda_style)
        ws.write(5, 1, '', tasa_style)
        ws.write(5, 2, '', tasa_style)
        ws.write(5, 3, '', tasa_style)
        ws.write(5, 4, '', tasa_style)
        ws.write_formula('F6', '=+F5*{0}'.format(tasa_decimal), tasa_derecha_style)

        ws.write(8, 0, 'Participación por distribuir', base_izquierda_style)
        ws.write(8, 1, '', base_style)
        ws.write(8, 2, '', base_style)
        ws.write(8, 3, '', base_style)
        ws.write(8, 4, '', base_style)
        ws.write(8, 5, 'Factor', factor_style)

        ws.write(9, 0, 'En base a los días laborados', base_dias_izquierda_style)
        ws.write(9, 1, '', base_dias_style)
        ws.write(9, 2, '', base_dias_style)
        ws.write(9, 3, '', base_dias_style)
        ws.write_formula('E10', '=+$F$6/2', base_dias_calculo_style)
        ws.write_formula('F10', '=+E10/H{0}'.format(16 + len(employee_ids)), base_dias_factor_style)

        ws.write(10, 0, 'En base al sueldo total', tasa_izquierda_style)
        ws.write(10, 1, '', tasa_style)
        ws.write(10, 2, '', tasa_style)
        ws.write(10, 3, '', tasa_style)
        ws.write(10, 4, '', tasa_style)
        ws.write_formula('E11', '=+$F$6/2', base_rem_calculo_style)
        ws.write_formula('F11', '=+E11/I{0}'.format(16 + len(employee_ids)), base_rem_derecha_style)

        ws.write_formula('E12', '=SUM(E10:E11)', tot_calculo_style)

        ws.merge_range('L14:M14', 'En función', cabecera_style)

        cabeceras = self.get_cabeceras()
        for cabecera in cabeceras:
            ws.write(14, cabecera[0], cabecera[1], cabecera_style)

        for num, employee_id in enumerate(employee_ids):
            detalles = self.get_detalle(num, payslip_ids, employee_id)
            for detalle in detalles:
                if detalle[0] == 'formula':
                    ws.write_formula(detalle[1], detalle[2], eval(detalle[3]))
                else:
                    ws.write(detalle[0], detalle[1], detalle[2], eval(detalle[3]))
            # employee_payslip_ids = payslip_ids.filtered(lambda x: x.employee_id == employee_id)
            # tot_dias = sum(employee_payslip_ids.line_ids.filtered(
            #     lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_DT_UTI')
            # ).mapped('total'))
            # tot_rem = sum(employee_payslip_ids.line_ids.filtered(
            #     lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_REM_UTI')
            # ).mapped('total'))
            # bank_account_id = employee_id.bank_account_ids.filtered(
            #     lambda o: o.hr_tipo_mov == 'SUELDO'
            # )
            # if len(bank_account_id) > 1:
            #     raise UserError('Se encontró más de 1 cuenta de tipo Sueldo para el empleado {0}'.format(
            #         employee_id.name
            #     ))
            # ws.write(15 + num, 0, num + 1, general_style)
            # ws.write(15 + num, 1, 'Activo' if employee_id.active else 'Cesado', general_style)
            # ws.write(15 + num, 2, employee_id.identification_id if employee_id.identification_id else '', general_style)
            # ws.write(15 + num, 3, employee_id.name, general_style)
            # ws.write(15 + num, 4, bank_account_id.bank_id.name if bank_account_id.bank_id.name else '', general_style)
            # ws.write(15 + num, 5, bank_account_id.acc_number if bank_account_id.acc_number else '', general_style)
            # ws.write(15 + num, 6, bank_account_id.acc_cii if bank_account_id.acc_cii else '', general_style)
            # ws.write(15 + num, 7, tot_dias, num_style)
            # ws.write(15 + num, 8, tot_rem, num_style)
            # ws.write_formula('L{0}'.format(16 + num), '=+H{0}*$F$10'.format(16 + num), num_style)
            # ws.write_formula('M{0}'.format(16 + num), '=+I{0}*$F$11'.format(16 + num), num_style)
            # ws.write_formula('O{0}'.format(16 + num), '=+L{0}+M{0}'.format(16 + num), num_style)

        ws.merge_range('A{0}:G{0}'.format(16 + len(employee_ids)), 'Total', total_texto_style)
        ws.write_formula('H{0}'.format(16 + len(employee_ids)), '=SUM(H16:H{0})'.format(15 + len(employee_ids)), total_num_style)
        ws.write_formula('I{0}'.format(16 + len(employee_ids)), '=SUM(I16:I{0})'.format(15 + len(employee_ids)), total_num_style)
        ws.write_formula('L{0}'.format(16 + len(employee_ids)), '=SUM(L16:L{0})'.format(15 + len(employee_ids)), total_num_style)
        ws.write_formula('M{0}'.format(16 + len(employee_ids)), '=SUM(M16:M{0})'.format(15 + len(employee_ids)), total_num_style)
        ws.write_formula('O{0}'.format(16 + len(employee_ids)), '=SUM(O16:O{0})'.format(15 + len(employee_ids)), total_num_style)

        ws.set_column('A:A', 11)
        ws.set_column('B:B', 7)
        ws.set_column('C:C', 10)
        ws.set_column('D:D', 42)
        ws.set_column('E:E', 14)
        ws.set_column('F:G', 21)
        ws.set_column('H:J', 13)
        ws.set_column('K:K', 19)
        ws.set_column('L:M', 10)
        ws.set_column('N:N', 19)
        ws.set_column('O:R', 14)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = 'Utilidades {0}'.format(self.ano_id.name)

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=utilidad.excel.wizard'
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

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)

    def get_cabeceras(self):
        return [
            [0, 'N°'],
            [1, 'Estado'],
            [2, 'Dni'],
            [3, 'Colaborador'],
            [4, 'Entidad bancaria'],
            [5, 'Núm. Cuenta'],
            [6, 'CCI'],
            [7, 'Total días'],
            [8, 'Total bruto'],
            [11, 'Días'],
            [12, 'Renta'],
            [14, 'Utilidad {0}'.format(self.ano_id.name)],
        ]

    def get_detalle(self, num, payslip_ids, employee_id):
        employee_payslip_ids = payslip_ids.filtered(lambda x: x.employee_id == employee_id)
        tot_dias = sum(employee_payslip_ids.line_ids.filtered(
            lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_DT_UTI')
        ).mapped('total'))
        tot_rem = sum(employee_payslip_ids.line_ids.filtered(
            lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_REM_UTI')
        ).mapped('total'))
        bank_account_id = employee_id.bank_account_ids.filtered(
            lambda o: o.hr_tipo_mov == 'SUELDO'
        )
        if len(bank_account_id) > 1:
            raise UserError('Se encontró más de 1 cuenta de tipo Sueldo para el empleado {0}'.format(
                employee_id.name
            ))

        return [
            [15 + num, 0, num + 1, 'general_style'],
            [15 + num, 1, 'Activo' if employee_id.active else 'Cesado', 'general_style'],
            [15 + num, 2, employee_id.identification_id if employee_id.identification_id else '', 'general_style'],
            [15 + num, 3, employee_id.name, 'general_style'],
            [15 + num, 4, bank_account_id.bank_id.name if bank_account_id.bank_id.name else '', 'general_style'],
            [15 + num, 5, bank_account_id.acc_number if bank_account_id.acc_number else '', 'general_style'],
            [15 + num, 6, bank_account_id.acc_cii if bank_account_id.acc_cii else '', 'general_style'],
            [15 + num, 7, tot_dias, 'num_style'],
            [15 + num, 8, tot_rem, 'num_style'],
            ['formula', 'L{0}'.format(16 + num), '=+H{0}*$F$10'.format(16 + num), 'num_style'],
            ['formula', 'M{0}'.format(16 + num), '=+I{0}*$F$11'.format(16 + num), 'num_style'],
            ['formula', 'O{0}'.format(16 + num), '=+L{0}+M{0}'.format(16 + num), 'num_style'],
        ]
