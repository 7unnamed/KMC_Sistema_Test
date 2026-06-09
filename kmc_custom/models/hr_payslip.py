# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'


    def get_renta_quinta_retencion_mensual(self, impuesto_anual, previous_month_impuesto_anual, sueldo_variado, mes_variacion):
        return impuesto_anual / 12 if impuesto_anual else 0.0

    # def get_costo_hora(self, sueldo_nominal, asignacion_familiar):
    #     res = super(HrPayslip, self).get_costo_hora(sueldo_nominal, asignacion_familiar)
    #     return self.my_round(res, 2)
    #
    # def get_factor(self, costo_hora, factor):
    #     res = super(HrPayslip, self).get_factor(costo_hora, factor)
    #     return self.my_round(res, 2)

    def get_bono_prom(self, planilla_id):
        bono_tot_rule_id = self.env.ref('kmc_custom.hr_salary_rule_BONOTOT')
        bono_prom = self.my_round(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id == bono_tot_rule_id).promedio, 2)
        return bono_prom

    def get_bono_prom_menor_6_meses(self, planilla_id, ctd_planillas):
        bono_tot_rule_id = self.env.ref('kmc_custom.hr_salary_rule_BONOTOT')
        bono_prom = self.my_round(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id == bono_tot_rule_id).total / ctd_planillas, 2)
        return bono_prom
