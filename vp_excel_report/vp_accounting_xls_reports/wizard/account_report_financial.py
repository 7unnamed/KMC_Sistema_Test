# -*- encoding: utf-8 -*-

from odoo import fields, models, _, api
from odoo.exceptions import UserError


class GeneralLedger(models.TransientModel):
    _inherit = "account.common.report"

    def plbs_generate_xls(self):
        pdf_data = self.check_report()
        return self.env.ref('vp_accounting_xls_reports.vp_report_xlsx').report_action(self, data=pdf_data['data'])
