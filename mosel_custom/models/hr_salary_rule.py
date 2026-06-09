# -*- coding: utf-8 -*-


from odoo import fields, models


class HrSalaryRule(models.Model):
    _inherit = 'hr.salary.rule'

    usado_5ta = fields.Boolean(
        string='Usado para cálculo retención 5ta',
        copy=False,
    )
