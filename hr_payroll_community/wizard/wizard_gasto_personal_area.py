# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardGastoPersonalArea(models.TransientModel):
    _name = "wizard.gasto.personal.area"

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
    mes = fields.Selection(selection=[
        ('01', 'Enero'),
        ('02', 'Febrero'),
        ('03', 'Marzo'),
        ('04', 'Abril'),
        ('05', 'Mayo'),
        ('06', 'Junio'),
        ('07', 'Julio'),
        ('08', 'Agosto'),
        ('09', 'Septiembre'),
        ('10', 'Octubre'),
        ('11', 'Noviembre'),
        ('12', 'Diciembre'),
    ], string='Mes')
    filecontent = fields.Binary(string='Archivo')

    def generar_reporte(self):
        nombre_mes = dict(self._fields['mes'].selection).get(self.mes)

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

        data_number_style = wb.add_format({
            'num_format': '0.00',
            'border': 1,
        })

        data_style = wb.add_format({
            'border': 1,
        })

        total_style = wb.add_format({
            'bold': True,
            'border': 1,
            'num_format': '0.00',
        })

        total_number_style = wb.add_format({
            'bold': True,
            'border': 1,
            'num_format': '0.00',
        })

        ws.write(0, 0, 'GASTOS DE PERSONAL - POR ÁREAS', titulo_style)
        ws.write(1, 0, '{0} {1}'.format(nombre_mes.upper(), self.ano_id.name), titulo_style)

        ws.write(3, 0, 'Nº', cabecera_style)
        ws.write(3, 1, 'Área', cabecera_style)
        ws.write(3, 2, 'Sueldos', cabecera_style)
        ws.write(3, 3, 'Gratificac.', cabecera_style)
        ws.write(3, 4, 'Vacaciones', cabecera_style)
        ws.write(3, 5, 'CTS', cabecera_style)
        ws.write(3, 6, 'Comisiones', cabecera_style)
        ws.write(3, 7, 'Essalud', cabecera_style)
        ws.write(3, 8, 'Movilidad', cabecera_style)
        ws.write(3, 9, 'Bonificac.', cabecera_style)
        ws.write(3, 10, 'Asig. Familiar', cabecera_style)
        ws.write(3, 11, 'Horas extras', cabecera_style)
        ws.write(3, 12, 'Descanso médico', cabecera_style)
        ws.write(3, 13, 'Sub total', cabecera_style)
        ws.write(3, 14, '%', cabecera_style)

        department_ids = self.env['hr.department'].search([])
        num = 0
        fin_planilla = int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla'))
        payslip_ids = self.env['hr.payslip'].search([
            ('date_to', '=', '{0}-{1}-{2}'.format(self.ano_id.name, self.mes, fin_planilla)),
            ('employee_id.department_id', '!=', False),
        ])
        total_sueldo = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'SNOMINAL').mapped('total'))
        total_gratificacion = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'GRATPROP').mapped('total'))
        total_vacaciones = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'VAC').mapped('total'))
        total_cts = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'CTSDCTA').mapped('total'))
        total_comisiones = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'BONOTOT').mapped('total'))
        total_essalud = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'RPS').mapped('total'))
        total_movilidad = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'BONOMOV').mapped('total'))
        total_bonificacion = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'BONOTOT').mapped('total'))
        total_asig_fam = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'ASIG').mapped('total'))
        total_hora_extra = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'HE001').mapped('total'))
        total_des_medico = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'DME').mapped('total'))
        total = total_sueldo + total_gratificacion + total_vacaciones + total_cts + total_comisiones + total_essalud + total_movilidad + total_bonificacion + total_asig_fam + total_hora_extra + total_des_medico

        for department_id in department_ids:
            employee_ids = self.env['hr.employee'].search([
                ('department_id', '=', department_id.id)
            ])
            payslip_ids = self.env['hr.payslip'].search([
                ('date_to', '=', '{0}-{1}-{2}'.format(self.ano_id.name, self.mes, fin_planilla)),
                ('employee_id', 'in', employee_ids.ids),
                # ('state', '=', 'done'),
            ])
            if payslip_ids:
                sueldo = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'SNOMINAL').mapped('total'))
                gratificacion = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'GRATPROP').mapped('total'))
                vacaciones = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'VAC').mapped('total'))
                cts = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'CTSDCTA').mapped('total'))
                comisiones = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'BONOTOT').mapped('total'))
                essalud = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'RPS').mapped('total'))
                movilidad = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'BONOMOV').mapped('total'))
                bonificacion = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'BONOTOT').mapped('total'))
                asig_fam = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'ASIG').mapped('total'))
                hora_extra = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'HE001').mapped('total'))
                des_medico = sum(payslip_ids.line_ids.filtered(lambda x: x.code == 'DME').mapped('total'))
                sub_total = sueldo + gratificacion + vacaciones + cts + comisiones + essalud + movilidad + bonificacion + asig_fam + hora_extra + des_medico
                ws.write(4 + num, 0, '{0}'.format(num + 1), data_style)
                ws.write(4 + num, 1, department_id.name, data_style)
                ws.write(4 + num, 2, sueldo, data_number_style)
                ws.write(4 + num, 3, gratificacion, data_number_style)
                ws.write(4 + num, 4, vacaciones, data_number_style)
                ws.write(4 + num, 5, cts, data_number_style)
                ws.write(4 + num, 6, comisiones, data_number_style)
                ws.write(4 + num, 7, essalud, data_number_style)
                ws.write(4 + num, 8, movilidad, data_number_style)
                ws.write(4 + num, 9, bonificacion, data_number_style)
                ws.write(4 + num, 10, asig_fam, data_number_style)
                ws.write(4 + num, 11, hora_extra, data_number_style)
                ws.write(4 + num, 12, des_medico, data_number_style)
                ws.write(4 + num, 13, sub_total, data_number_style)
                ws.write(4 + num, 14, sub_total * 100 / total, data_number_style)
                num += 1

        ws.write(4 + num, 1, 'Suma Total', total_style)
        ws.write(4 + num, 2, total_sueldo, total_number_style)
        ws.write(4 + num, 3, total_gratificacion, total_number_style)
        ws.write(4 + num, 4, total_vacaciones, total_number_style)
        ws.write(4 + num, 5, total_cts, total_number_style)
        ws.write(4 + num, 6, total_comisiones, total_number_style)
        ws.write(4 + num, 7, total_essalud, total_number_style)
        ws.write(4 + num, 8, total_movilidad, total_number_style)
        ws.write(4 + num, 9, total_bonificacion, total_number_style)
        ws.write(4 + num, 10, total_asig_fam, total_number_style)
        ws.write(4 + num, 11, total_hora_extra, total_number_style)
        ws.write(4 + num, 12, total_des_medico, total_number_style)
        ws.write(4 + num, 13, total, total_number_style)
        ws.write(4 + num, 14, 100, total_number_style)

        ws.set_column('A:A', 4)
        ws.set_column('B:B', 50)
        ws.set_column('C:O', 20)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Gasto_personal_area_{0}_{1}'.format(nombre_mes, self.ano_id.name))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=wizard.gasto.personal.area'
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
