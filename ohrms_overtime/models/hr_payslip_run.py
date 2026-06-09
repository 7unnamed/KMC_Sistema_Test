# -*- coding: utf-8 -*-

from dateutil import relativedelta
from dateutil import tz
import pandas as pd
import time
import babel
from odoo import models, fields, api, tools, _
from odoo.exceptions import UserError, ValidationError
from odoo.addons.resource.models.resource import HOURS_PER_DAY
from datetime import datetime, timedelta
import pytz
import calendar


class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    año_mes = fields.Date(string="Año/Mes", store=True)

    @api.onchange('año_mes')
    def _onchange_año_mes(self):
        for payslip_run in self:
            if payslip_run.año_mes:
                year = payslip_run.año_mes.year
                month = payslip_run.año_mes.month
                last_day = calendar.monthrange(year, month)[1]
                payslip_run.date_start = payslip_run.año_mes
                payslip_run.date_end = payslip_run.año_mes.replace(day=last_day)
                ttyme = datetime.fromtimestamp(time.mktime(time.strptime(str(payslip_run.año_mes), "%Y-%m-%d")))
                locale = self.env.context.get('lang') or 'es_PE'
                payslip_run.name = _('PLANILLA DE PAGO PERIODO %s') % ( tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale)).upper())
            else:
                payslip_run.name= False
                payslip_run.date_start = False
                payslip_run.date_end = False

    def traer_reglas_salariales(self):
        reglas_salariales = super(HrPayslipRun, self).traer_reglas_salariales()
        reglas_salariales.append(self.env.ref('ohrms_overtime.hr_salary_rule_overtime_1').id)
        reglas_salariales.append(self.env.ref('ohrms_overtime.hr_salary_rule_overtime_2').id)
        return reglas_salariales
