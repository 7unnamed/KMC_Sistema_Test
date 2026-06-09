# -*- coding: utf-8 -*-

from odoo import api, models, fields


class Cts(models.Model):
    _inherit = 'cts'

    def get_promedio_bono(self, planilla_id):
        bono_tot = planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('kmc_custom.hr_salary_rule_BONOTOTCTS')).promedio
        return bono_tot
