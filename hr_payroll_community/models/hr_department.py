# -*- coding:utf-8 -*-

from odoo import api, models, fields


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta departamento',
    )
    account_dest_id = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta destino',
    )
