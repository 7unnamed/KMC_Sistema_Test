# -*- coding: utf-8 -*-

import math
import dateutil.parser

from num2words import num2words
from dateutil.relativedelta import relativedelta

from odoo import api, models, fields
from odoo.exceptions import UserError


class LiquidacionWizard(models.TransientModel):
    _inherit = "liquidacion.wizard"

    def get_bono_prom(self, planilla_id):
        bono_tot_rule_id = self.env.ref('kmc_custom.hr_salary_rule_BONOTOT')
        bono_prom = self.my_round(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id == bono_tot_rule_id).promedio, 2)
        return bono_prom

    def get_bono_prom_menor_6_meses(self, planilla_id, ctd_planillas):
        bono_tot_rule_id = self.env.ref('kmc_custom.hr_salary_rule_BONOTOT')
        bono_prom = self.my_round(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id == bono_tot_rule_id).total / ctd_planillas, 2)
        return bono_prom
