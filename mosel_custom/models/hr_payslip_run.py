# -*- coding: utf-8 -*-

import io
import base64
import xlsxwriter

from odoo import models, fields
from odoo.exceptions import UserError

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


class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    def get_payroll_account(self, renta_sunat):
        if renta_sunat == 'RENTA_4TA':
            tipo_pago = '2'
            account_id = self.env.company.cuenta_x_pagar_honorarios_soles
        else:
            tipo_pago = '3'
            account_id = self.env.company.cuenta_x_pagar_5ta_cat
        return account_id, tipo_pago

    def generar_planillon(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 18,
            'bold': True,
        })
        sub_titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 15,
            'bold': True,
        })
        cabecera_style = wb.add_format({
            'font_color': '#DAEEF3',
            'bg_color': 'black',
            'bold': True,
            'font_size': 13,
            'align': 'center',
            'valign': 'vcenter',
        })
        total_style = wb.add_format({
            'top': 1,
            'bottom': 6,
            'bold': True,
        })
        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
        })

        mes = MESES[self.date_end.month]
        ano = self.date_end.year
        ws.write(0, 0, 'PLANILLA DE REMUNERACIONES', titulo_style)
        ws.write(1, 0, '{0} {1}'.format(mes, ano), sub_titulo_style)

        ws.write(3, 0, 'DNI', cabecera_style)
        ws.write(3, 1, 'APELLIDOS Y NOMBRES', cabecera_style)
        ws.write(3, 2, 'POSICIÓN', cabecera_style)
        ws.write(3, 3, 'DEPARTAMENTO', cabecera_style)
        ws.write(3, 4, 'FI PLANILLA', cabecera_style)
        ws.write(3, 5, 'CP FIJO/INDETERMINADO', cabecera_style)
        ws.write(3, 6, 'SUELDO NOMINAL', cabecera_style)
        ws.write(3, 7, 'CCUSP', cabecera_style)
        ws.write(3, 8, 'AFP', cabecera_style)
        ws.write(3, 9, 'MIXTA O FLUJO', cabecera_style)
        ws.write(3, 10, 'APORTE', cabecera_style)
        ws.write(3, 11, 'COMISIÓN', cabecera_style)
        ws.write(3, 12, 'PRIMA', cabecera_style)

        num = 0
        slip_ids = self.slip_ids
        slip_ids |= self.env['hr.payslip'].search([
            ('date_from', '=', self.date_end.replace(day=1)),
        ])
        rule_ids = slip_ids.line_ids.salary_rule_id.filtered(
            lambda x: x.code not in [
                'SNOMINAL',
                'HABAOBL1', 'HABAOBL', 'INTAOBL', 'INTAOBL1', 'PRIAOBL', 'PRIAOBL1', 'PROAOBL', 'PROAOBL1', 'ONP',
                'HABCVAR', 'HABCVAR1', 'INTCVAR1', 'INTCVAR', 'PRICVAR', 'PRICVAR1', 'PROCVAR', 'PROCVAR1',
                'HABPSEG', 'HABPSEG1', 'INTPSEG1', 'INTPSEG', 'PRIPSEG1', 'PRIPSEG', 'PROPSEG1', 'PROPSEG'
            ]
        ).sorted(lambda x: x.sequence)
        for num, rule_id in enumerate(rule_ids):
            ws.write(3, 13 + num, rule_id.code, cabecera_style)
        ws.write(3, 13 + num + 1, 'TOTAL', cabecera_style)

        total = [0] * len(rule_ids)
        for num, slip_id in enumerate(slip_ids):
            sistema_pension = 'ONP'
            flujo_mixta = 'FLUJO'
            if slip_id.employee_id.sistema_pension == 'afp':
                sistema_pension = slip_id.employee_id.afp_id.name
            if slip_id.employee_id.mixta:
                flujo_mixta = 'MIXTA'
            aporte = sum(slip_id.line_ids.filtered(
                lambda x: x.code in ['HABAOBL1', 'HABAOBL', 'INTAOBL', 'INTAOBL1', 'PRIAOBL', 'PRIAOBL1', 'PROAOBL', 'PROAOBL1', 'ONP']
            ).mapped('total'))
            comision = sum(slip_id.line_ids.filtered(
                lambda x: x.code in ['HABCVAR', 'HABCVAR1', 'INTCVAR1', 'INTCVAR', 'PRICVAR', 'PRICVAR1', 'PROCVAR', 'PROCVAR1']
            ).mapped('total'))
            prima = sum(slip_id.line_ids.filtered(
                lambda x: x.code in ['HABPSEG', 'HABPSEG1', 'INTPSEG1', 'INTPSEG', 'PRIPSEG1', 'PRIPSEG', 'PROPSEG1', 'PROPSEG']
            ).mapped('total'))
            ws.write(4 + num, 0, slip_id.employee_id.identification_id)
            ws.write(4 + num, 1, slip_id.employee_id.name)
            ws.write(4 + num, 2, slip_id.employee_id.job_title)
            ws.write(4 + num, 3, slip_id.employee_id.department_id.name)
            ws.write(4 + num, 4, slip_id.employee_id.first_contract_date, fch_style)
            ws.write(4 + num, 5, slip_id.employee_id.contract_id.type_id.name)
            ws.write(4 + num, 6, slip_id.sueldo_nominal)
            ws.write(4 + num, 7, slip_id.employee_id.carnet_afp if slip_id.employee_id.carnet_afp else '')
            ws.write(4 + num, 8, sistema_pension)
            ws.write(4 + num, 9, flujo_mixta if sistema_pension != 'ONP' else '')
            ws.write(4 + num, 10, aporte)
            ws.write(4 + num, 11, comision)
            ws.write(4 + num, 12, prima)

            subtotal = 0
            num2 = 0
            for num2, rule_id in enumerate(rule_ids):
                rule_id = slip_id.line_ids.filtered(lambda x: x.salary_rule_id == rule_id)
                total[num2] += rule_id.total
                if rule_id and rule_id.total:
                    subtotal += rule_id.total
                    ws.write(4 + num, 13 + num2, rule_id.total)
            ws.write(4 + num, 13 + num2 + 1, subtotal)

        ws.write(6 + num, 1, 'TOTAL')
        num3 = 0
        for num3 in range(0, len(total)):
            ws.write(6 + num, 13 + num3, total[num3], total_style)

        ws.write(6 + num, 13 + num3 + 1, sum(total), total_style)

        ws.set_column('A:A', 10)
        ws.set_column('B:B', 35)
        ws.set_column('C:ZZ', 17)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Planillon_{0}_{1}'.format(mes, ano))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=hr.payslip.run'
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
