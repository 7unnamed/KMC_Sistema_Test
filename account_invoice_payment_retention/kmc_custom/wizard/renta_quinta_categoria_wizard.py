# -*- coding: utf-8 -*-

import dateutil.parser
import math

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio','agosto', 'setiembre', 'octubre', 'noviembre', 'diciembre']


class RentaQuintaCategoriaWizard(models.TransientModel):
    _inherit = 'renta.quinta.categoria.wizard'

    def _get_bono_movilidad(self, payslip_lines, month):
        return payslip_lines.employee_id.bono_movilidad

    def _get_bono_empleado_fijo(self, empleado, month, name):
        if empleado.categoria_kmc == 'empleado_fijo':
            if month > 1:
                mes_actual = MESES[month - 1]
                mes_anterior = MESES[month - 2]
                regla_quinta_id = self.env['renta.quinta.categoria'].search([
                    ('empleado', '=', empleado.id),
                    ('year', '=', self.year),
                    ('concepto', '=', name)
                ])
                valor_mes_anterior = getattr(regla_quinta_id, mes_anterior, 0)
                regla_quinta_id.write({mes_actual: valor_mes_anterior})
                return valor_mes_anterior
            else:
                return 0

    def calcular_gratificacion(self, month, payslip_lines):
        # CAMBIO SOLICITADO POR ORLANDO: 28/08/2024
        # NO SE HA PROBADO: PIDIERON CAMBIO, PARA QUE EN JULIO SE MUESTRE LA GRATI DE DICIMBRE DEL
        # ANO ANTERIOR Y SE PROYECTE TB A DICIEMBRE DE ESTE ANO
        fch_ingreso = payslip_lines.employee_id.contract_id.first_contract_date
        gratificacion = payslip_lines.employee_id.contract_id.wage
        if payslip_lines.employee_id.asignacion_familiar:
            gratificacion += 102.50
        if month in [8, 12]:
            # SI INGRESO DESPUES DEL 14 DE DICIEMBRE, NO RECIBE GRATI EN DICIEMBRE
            fch_maxima = dateutil.parser.parse('{0}-12-14'.format(self.year)).date()
            if fch_ingreso > fch_maxima:
                return 0
            payslip_line_ids = self.env['hr.payslip.line'].search([
                ('employee_id', '=', payslip_lines.employee_id.id),
                ('slip_id.date_to', '>', '{0}-07-01'.format(self.year)),
                ('slip_id.date_to', '<=', '{0}-07-31'.format(self.year)),
                ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
            ])
            if payslip_line_ids:
                gratificacion_anterior = payslip_line_ids.total
                if gratificacion > gratificacion_anterior:
                    return gratificacion
                return gratificacion_anterior
        elif month in [1, 7]:
            # SI INGRESO DESPUES DEL 14 DE JULIO, NO RECIBE GRATI EN JULIO
            fch_maxima = dateutil.parser.parse('{0}-07-14'.format(self.year)).date()
            if fch_ingreso > fch_maxima:
                return 0
            ano_anterior = str(int(self.year) - 1)
            payslip_line_ids = self.env['hr.payslip.line'].search([
                ('employee_id', '=', payslip_lines.employee_id.id),
                ('slip_id.date_to', '>', '{0}-12-01'.format(ano_anterior)),
                ('slip_id.date_to', '<=', '{0}-12-31'.format(ano_anterior)),
                ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
            ])
            if payslip_line_ids:
                gratificacion_anterior = payslip_line_ids.total
                if gratificacion > gratificacion_anterior:
                    return gratificacion
                return gratificacion_anterior

        return gratificacion

    def remuneracion_variable(self, empleado):
        if empleado.categoria_kmc == 'empleado_variable':
            rem_variable_data = {}
            regla_gratificacion = self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').name
            regla_bono_extraordinario = self.env.ref('hr_payroll_community.hr_salary_rule_GRATBONIF').name
            rem_variable_tot_ids = self.env['renta.quinta.categoria'].search([
                ('empleado', '=', empleado.id),
                ('year', '=', self.year),
            ])
            rem_variable_ids = rem_variable_tot_ids.filtered(
                lambda x: x.concepto != regla_gratificacion and
                          x.concepto != regla_bono_extraordinario and
                          x.concepto != 'Remuneración variable'
            )

            fecha_planilla_enero = '{0}-01-{1}'.format(
                self.year,
                int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla')),
            )
            fecha_planilla_enero = dateutil.parser.parse(fecha_planilla_enero).date()
            proyectado = False
            monto = 0
            for x in range(0, 12):
                dominio = [
                    ('employee_id', '=', empleado.id),
                    ('date_to', '=', fecha_planilla_enero + relativedelta(months=x)),
                ]
                if x < 11:
                    dominio.append(('state', '=', 'done'))
                payslip_id = self.env['hr.payslip'].search(dominio)
                if payslip_id:
                    rem_variable_data[MESES[x]] = 0
                else:
                    if not proyectado:
                        proyectado = True
                        for y in range(0, 3):
                            if x - y >= 0:
                                monto += sum(rem_variable_ids.mapped(MESES[x - y]))
                                # planilla_mes_id = self.env['hr.payslip'].search([
                                #     ('employee_id', '=', empleado.id),
                                #     ('date_to', '=', fecha_planilla_enero + relativedelta(months=x - y)),
                                # ])
                                # if planilla_mes_id:
                                #     descanso_line_rule_ids = planilla_mes_id.line_ids.filtered(
                                #         lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_DME') or
                                #                   x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_LICGOCES')
                                #     )
                                #     if descanso_line_rule_ids:
                                #         monto += sum(descanso_line_rule_ids.mapped('total'))
                            else:
                                rem_variable_ano_pasado_tot_ids = self.env['renta.quinta.categoria'].search([
                                    ('empleado', '=', empleado.id),
                                    ('year', '=', int(self.year) - 1),
                                ])
                                rem_variable_ano_pasado_ids = rem_variable_ano_pasado_tot_ids.filtered(
                                    lambda x: x.concepto != regla_gratificacion and
                                              x.concepto != regla_bono_extraordinario and
                                              x.concepto != 'Remuneración variable'
                                )
                                if rem_variable_ano_pasado_ids:
                                    monto += sum(rem_variable_ano_pasado_ids.mapped(MESES[12 + x - y]))

                                # planilla_mes_anterior_id = self.env['hr.payslip'].search([
                                #     ('employee_id', '=', empleado.id),
                                #     ('date_to', '=', fecha_planilla_enero + relativedelta(months=x - y)),
                                #     ('state', '=', 'done'),
                                # ])
                                # if planilla_mes_anterior_id:
                                #     descanso_line_rule_ids = planilla_mes_anterior_id.line_ids.filtered(
                                #         lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_DME') or
                                #                   x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_LICGOCES')
                                #     )
                                #     if descanso_line_rule_ids:
                                #         monto += sum(descanso_line_rule_ids.mapped('total'))
                        monto = monto / 3

                    rem_variable_data[MESES[x]] = monto
                    rem_variable_ids.write({MESES[x]: 0})

                    # if x in [5, 11]:
                        # gratificacion = empleado.contract_id.wage
                        # if empleado.asignacion_familiar:
                        #     gratificacion += 102.50
                        # year = str(int(self.year) - 1)
                        # payslip_ids = self.env['hr.payslip'].search([
                        #     ('employee_id', '=', empleado.id),
                        #     ('date_to', '>=', '{0}-01-01'.format(year)),
                        #     ('date_to', '<=', '{0}-12-31'.format(year)),
                        # ])
                        # historico_ids = payslip_ids.historico_ids.filtered(
                        #     lambda x: x.salary_rule_id != self.env.ref('kmc_custom.hr_salary_rule_BONOTOT')
                        # )
                        # gratificacion += sum(historico_ids.mapped('mes_presente')) / 12
                        # year = str(int(self.year) - 1)
                        # payslip_line_ids = self.env['hr.payslip.line'].search([
                        #     ('employee_id', '=', empleado.id),
                        #     ('slip_id.date_to', '>=', '{0}-01-01'.format(year)),
                        #     ('slip_id.date_to', '<=', '{0}-12-31'.format(year)),
                        #     ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
                        #     ('total', '>', 0)
                        # ])
                        # if payslip_line_ids:
                        #     gratificacion = sum(payslip_line_ids.mapped('total'))/len(payslip_line_ids)

            rem_variable_data.update({
                'empleado': empleado.id,
                'concepto': 'Remuneración variable',
                'year': self.year
            })
            rem_variable_id = self.env['renta.quinta.categoria'].search([
                ('empleado', '=', empleado.id),
                ('year', '=', self.year),
                ('concepto', '=', 'Remuneración variable'),
            ])
            if rem_variable_id:
                rem_variable_id.write(rem_variable_data)
            else:
                self.env['renta.quinta.categoria'].create(rem_variable_data)

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)