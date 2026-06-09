# -*- coding: utf-8 -*-

import calendar
from datetime import date

from dateutil.relativedelta import relativedelta
from decimal import Decimal, getcontext
from odoo.exceptions import UserError , ValidationError


from odoo import fields, models, api
import logging
_logger = logging.getLogger(__name__)


class SalaryAdvance(models.Model):
    _inherit = 'salary.advance'

    bono_regular = fields.Float(string='Bono regular S/.')

    def obtener_bonif_ext(self, nueva_base_imp):
        getcontext().prec = 10
        nueva_base_imp = Decimal(str(nueva_base_imp))
        factor = Decimal('0.09')
        return self.my_round(float(nueva_base_imp * factor), 2)

    def obtener_quinta_cat(self, payslip_id, dias_vac, rem_vacacional):
        por_ad_vac = self.employee_id.por_ad_vac
        quinta_cat = self.my_round(rem_vacacional * por_ad_vac / 100, 2)
        return quinta_cat

    def calcular_gratificacion(self):
        sueldo = self.employee_id.contract_id.wage
        self.sueldo_basico = sueldo
        asignacion_familiar = 0
        if self.employee_id.asignacion_familiar:
            # Obtén el valor de 'asignacion_familiar' desde ir.config_parameter
            asignacion_familiar = float(
                self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=0.0)
            )
        self.asignacion_familiar = asignacion_familiar

        payslip_id = self.env['hr.payslip'].search([
            ('employee_id', '=', self.employee_id.id),
        ], order='date_from desc', limit=1)

        payslip_inasistencias_id = payslip_id

        # ===== LÓGICA AÑADIDA PARA VALIDACIÓN DE MATERNIDAD =====
        if payslip_id:
            maternidad_leave_ids = self.env['hr.leave'].search([
                ('holiday_status_id.code', 'in', ['ANA', 'DNA']),  # códigos de licencias por maternidad
                ('request_date_from', '>=', '{0}-01-01'.format(payslip_id.date_to.year)),
                ('request_date_to', '<=', '{0}-12-31'.format(payslip_id.date_to.year)),
                ('employee_id', '=', self.employee_id.id)
            ], order='request_date_from asc')
            if maternidad_leave_ids:
                maternidad_leave_id = maternidad_leave_ids[0]
                payslip_primera_maternidad_id = self.env['hr.payslip'].search([
                    ('employee_id', '=', self.employee_id.id),
                    ('date_from', '<', maternidad_leave_id.request_date_from),
                    ('date_to', '>=', maternidad_leave_id.request_date_from),
                ], limit=1)
                if payslip_primera_maternidad_id:
                    payslip_id = payslip_primera_maternidad_id
                else:
                    # El descanso de maternidad inicia el mismo día que la planilla
                    payslip_primera_maternidad_id = self.env['hr.payslip'].search([
                        ('employee_id', '=', self.employee_id.id),
                        ('date_from', '=', maternidad_leave_id.request_date_from - relativedelta(months=1)),
                    ], limit=1)
                    if payslip_primera_maternidad_id:
                        payslip_id = payslip_primera_maternidad_id
        # ===== FIN LÓGICA AÑADIDA =====

        if payslip_id:
            # Lógica existente cuando hay payslip_id
            promedio_bon = self.my_round(payslip_id.historico_ids.filtered(
                lambda o: o.salary_rule_id == self.env.ref('kmc_custom.hr_salary_rule_BONOTOT')
            ).promedio,2)
            print(promedio_bon, payslip_id, payslip_id.historico_ids, payslip_id.historico_ids.filtered(
                lambda o: o.salary_rule_id == self.env.ref('kmc_custom.hr_salary_rule_BONOTOT')
            ).promedio)
            promedio_hor = sum(
                payslip_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'hora').mapped('promedio'))
            self.prom_ho_ext = promedio_hor
            self.prom_bon = promedio_bon
            print(self.prom_bon)
            bono_regular = self.employee_id.bono_regular
            self.bono_regular = bono_regular

            base_imponible = sueldo + asignacion_familiar + promedio_bon + promedio_hor + bono_regular
            print('sueldo', sueldo, 'asignacion', asignacion_familiar, 'prom bon', promedio_bon,'prom hoir', promedio_hor,'bon regular', bono_regular)
            self.base_imponible = base_imponible

            fch_inicio_grati = self.date.replace(month=7, day=1) if self.date.month == 12 else self.date.replace(
                month=1, day=1)
            fch_fin_grati = self.date.replace(month=12, day=31) if self.date.month == 12 else self.date.replace(month=6,
                                                                                                                day=30)
            # FUNC IONA BIEDN PARA LA GRATI DE DIC IEM BRE
            if payslip_id.contract_id.first_contract_date > fch_inicio_grati:
                dias = calendar.monthrange(self.date.year, payslip_id.contract_id.first_contract_date.month)[
                           1] - payslip_id.contract_id.first_contract_date.day + 1
                r = relativedelta(fch_fin_grati,
                                  payslip_id.contract_id.first_contract_date + relativedelta(days=dias - 1))
                meses = r.months
                if r.days >= 30:
                    meses += 1
                    dias = 0
                if dias >= 30:
                    meses += 1
                    dias = 0
                getcontext().prec = 10
                tot_decimal = Decimal(str(meses)) + Decimal(str(dias)) / Decimal('30')
                fracc = self.my_round(float(tot_decimal), 2)
                base_imponible_f = self.my_round(float(Decimal(str(base_imponible)) / Decimal('6') * Decimal(fracc)), 2)

            #funciona para julio?
            # if payslip_id.contract_id.first_contract_date > fch_inicio_grati:
            #     first_date = payslip_id.contract_id.first_contract_date
            #     dias_en_mes = calendar.monthrange(first_date.year, first_date.month)[1]
            #     _logger.info('→ Fecha inicio contrato: %s, Días en mes: %s', first_date, dias_en_mes)
            #
            #     # 🔥 Calcular total de días entre ambas fechas (INCLUYENDO el último día)
            #     dias_totales = (fch_fin_grati - first_date).days + 1
            #     _logger.info('→ Total días entre contrato y fin grati (incluye ambos extremos): %s', dias_totales)
            #     _logger.info('→ Fecha de fin de grati: %s', fch_fin_grati)
            #     _logger.info('→ Fecha de first date: %s', first_date)
            #
            #     # Calcular meses completos usando relativedelta
            #     delta = relativedelta(fch_fin_grati + relativedelta(days=1), first_date)
            #     meses = delta.years * 12 + delta.months
            #     _logger.info('→ delta years: %s', delta.years)
            #     _logger.info('→ delta monts: %s', delta.months)
            #
            #
            #     # 🔍 Días residuales = días totales - (meses * 30)
            #     dias_fraccion = dias_totales - (meses * 30) - 2
            #     _logger.info('→ Meses completos: %s, Días fracción estimados: %s', meses, dias_fraccion)
            #
            #     # Evaluar si contrato dura menos de 6 meses
            #     total_dias_meses = (fch_fin_grati.year - first_date.year) * 12 + fch_fin_grati.month - first_date.month
            #     _logger.info('→ Total meses entre contrato y fin grati (calendar): %s', total_dias_meses)
            #
            #     if total_dias_meses < 6 and dias_fraccion > 0:
            #         if first_date.month == 2 and dias_en_mes == 28:
            #             divisor = Decimal('30')
            #             dias_fraccion = min(dias_fraccion, 30)
            #             _logger.info('→ Mes febrero detectado. Divisor: 30. Días computados: %s', dias_fraccion)
            #         elif dias_en_mes == 31:
            #             divisor = Decimal('31')
            #             _logger.info('→ Mes con 31 días detectado. Divisor: 31')
            #         else:
            #             divisor = Decimal('30')
            #             _logger.info('→ Mes con 30 días. Divisor: 30')
            #     else:
            #         divisor = Decimal('30')
            #         _logger.info('→ No aplica ajuste especial. Divisor: 30')
            #
            #     # 🔢 Cálculo final de fracción
            #     getcontext().prec = 10
            #     tot_decimal = Decimal(str(meses)) + Decimal(str(dias_fraccion)) / divisor
            #     fracc = self.my_round(float(tot_decimal), 2)
            #     base_imponible_f = self.my_round(float(Decimal(str(base_imponible)) / Decimal('6') * Decimal(fracc)), 2)

                _logger.info('→ Fracción calculada: %s', fracc)
                _logger.info('→ Base imponible fraccionada: %s', base_imponible_f)
            else:
                fracc = 6
                base_imponible_f = base_imponible
        else:
            # Lógica alternativa cuando no hay payslip_id
            fch_fin_grati = self.date.replace(month=12, day=31) if self.date.month == 12 else self.date.replace(month=6,
                                                                                                                day=30)
            fch_ingreso = self.employee_id.contract_id.first_contract_date
            if fch_ingreso and isinstance(fch_ingreso, date):
                dias_trabajados = (fch_fin_grati - fch_ingreso).days + 1
                fracc = self.my_round((dias_trabajados / 30),2)
                print(fracc, sueldo)
                base_imponible_f = self.my_round((sueldo / 6) * fracc, 2)
                print(base_imponible_f)
            else:
                fracc = 0
                base_imponible_f = 0.0

        self.fraccion = fracc
        self.base_imponible_f = base_imponible_f
        # Inasistencias
        inasistencias = 0
        print(inasistencias)
        for x in range(0, 6):
            if payslip_inasistencias_id and payslip_inasistencias_id.date_from:
                planilla_anterior = self.env['hr.payslip'].search([
                    ('employee_id', '=', self.employee_id.id),
                    ('date_from', '=', payslip_inasistencias_id.date_from - relativedelta(months=x)),
                ], order='date_from desc', limit=1)
                if planilla_anterior:
                    inasistencias += planilla_anterior.line_ids.filtered(lambda x: x.code == 'INASISTD').total
                    #inasistencias += planilla_anterior.line_ids.filtered(lambda x: x.code == 'LICSGOCED').total
                    print(inasistencias)

            else:
                continue
        self.dias_ausencias = int(inasistencias)
        print(self.dias_ausencias)

        factor_dia = self.my_round(base_imponible_f / 180, 2)
        self.factor_dia = factor_dia
        monto_descontar = self.my_round(factor_dia * int(inasistencias), 2)
        self.monto_descontar = monto_descontar
        nueva_base_imp = self.my_round(base_imponible_f - monto_descontar, 2)
        self.nueva_base_imp = nueva_base_imp
        bonif_ext = self.obtener_bonif_ext(nueva_base_imp)
        self.bonif_ext = bonif_ext
        total = self.my_round(nueva_base_imp + bonif_ext, 2)
        ret_judicial = 0
        if self.employee_id.retjudp:
            ret_judicial = self.my_round(total * self.employee_id.retjudp_monto / 100, 2)
            total = self.my_round(total - ret_judicial, 2)
        if self.employee_id.retjudm:
            ret_judicial = self.employee_id.retjudm_monto
            total = self.my_round(total - ret_judicial, 2)
        self.ret_judicial = ret_judicial
        ade_grat = 0
        if self.date.month == 12:
            fch_inicial = self.date.replace(month=8, day=1)
            fch_final = self.date.replace(month=12, day=31)
        else:
            fch_inicial = self.date.replace(month=1, day=1)
            fch_final = self.date.replace(month=7, day=31)
        advance_ids = self.env['salary.advance'].search([
            ('employee_id', '=', self.employee_id.id),
            ('adelanto_id.code', '=', 'ADSUEG'),
            ('state', '=', 'approve'),
            ('date', '>=', fch_inicial),
            ('date', '<=', fch_final),
        ])
        if advance_ids:
            ade_grat = sum(advance_ids.mapped('total'))
        self.ade_grat = ade_grat
        total = self.my_round(total - ade_grat, 2)
        self.importe_fijo = total
        self.total = total