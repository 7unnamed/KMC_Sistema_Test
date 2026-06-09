# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    def traer_reglas_salariales(self):
        reglas_salariales = super(HrPayslipRun, self).traer_reglas_salariales()
        reglas_salariales.append(self.env.ref('informacion_parientes.hr_rule_ASIG').id)
        return reglas_salariales
