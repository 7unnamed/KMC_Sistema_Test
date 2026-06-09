# -*- coding: utf-8 -*-

from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    bono_telefono = fields.Float(string='Bono Teléfono S/.')
    tasa_impuesto_renta = fields.Float(string='Tasa impuesto renta (%)')
