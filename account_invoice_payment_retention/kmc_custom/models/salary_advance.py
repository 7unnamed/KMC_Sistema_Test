# -*- coding: utf-8 -*-

import calendar

from dateutil.relativedelta import relativedelta
from decimal import Decimal, getcontext

from odoo import fields, models, api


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
            asignacion_familiar = 102.50  # TODO: Cambiar a configuracion
        self.asignacion_familiar = asignacion_familiar
        payslip_id = self.env['hr.payslip'].search([
            ('employee_id', '=', self.employee_id.id),
            # ('state', '=', 'done'),
        ], order='date_from desc', limit=1)
        promedio_bon = payslip_id.historico_ids.filtered(
            lambda o: o.salary_rule_id == self.env.ref('kmc_custom.hr_salary_rule_BONOTOT')
        ).promedio
        promedio_hor = sum(payslip_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'hora').mapped('promedio'))
        self.prom_ho_ext = promedio_hor
        self.prom_bon = promedio_bon
        bono_regular = self.employee_id.bono_regular
        self.bono_regular = bono_regular
        base_imponible = sueldo + asignacion_familiar + promedio_bon + promedio_hor + bono_regular
        self.base_imponible = base_imponible
        fch_inicio_grati = self.date.replace(month=7, day=1) if self.date.month == 12 else self.date.replace(month=1, day=1)
        fch_fin_grati = self.date.replace(month=12, day=31) if self.date.month == 12 else self.date.replace(month=6, day=30)
        if payslip_id.contract_id.first_contract_date > fch_inicio_grati:
            dias = calendar.monthrange(self.date.year, payslip_id.contract_id.first_contract_date.month)[1] - payslip_id.contract_id.first_contract_date.day + 1
            r = relativedelta(fch_fin_grati, payslip_id.contract_id.first_contract_date + relativedelta(days=dias - 1))
            meses = r.months
            if r.days >= 30:
                meses += 1
                dias = 0
            if dias >= 30:
                meses += 1
                dias = 0
            getcontext().prec = 10
            tot_decimal = Decimal(str(meses)) + Decimal(str(dias))/Decimal('30')
            fracc = self.my_round(float(tot_decimal), 2)
            base_imponible_f = self.my_round(float(Decimal(str(base_imponible)) / Decimal('6') * Decimal(fracc)), 2)
        else:
            fracc = 6
            base_imponible_f = self.my_round(base_imponible, 2)
        self.fraccion = fracc
        self.base_imponible_f = base_imponible_f
        # Inasistencias
        inasistencias = 0
        for x in range(0, 6):
            planilla_anterior = self.env['hr.payslip'].search([
                ('employee_id', '=', self.employee_id.id),
                ('date_from', '=', payslip_id.date_from - relativedelta(months=x)),
            ], order='date_from desc', limit=1)
            if planilla_anterior:
                inasistencias += planilla_anterior.line_ids.filtered(lambda x: x.code == 'INASISTD').total
                inasistencias += planilla_anterior.line_ids.filtered(lambda x: x.code == 'LICSGOCED').total
        self.dias_ausencias = int(inasistencias)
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