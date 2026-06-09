# -*- coding: utf-8 -*-

from odoo import models, fields


class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    def traer_reglas_salariales(self):
        reglas_salariales = super(HrPayslipRun, self).traer_reglas_salariales()
        reglas_salariales.append(self.env.ref('ohrms_salary_advance.hr_payslip_rule_advance').id)
        return reglas_salariales
