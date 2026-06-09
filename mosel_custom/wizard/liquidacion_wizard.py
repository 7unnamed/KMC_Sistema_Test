# -*- coding: utf-8 -*-

import json

from odoo import api, models, fields


class LiquidacionWizard(models.TransientModel):
    _inherit = "liquidacion.wizard"

    @api.depends('employee_id')
    def _compute_adicional_mosel(self):
        payslip_obj = self.env['hr.payslip']
        for record in self:
            record.detalle_sueldo = payslip_obj.lbs_detalle_sueldo(record.employee_id)

    detalle_sueldo = fields.Char(
        string='Detalle sueldo',
        compute='_compute_adicional_mosel',
    )

    def get_detalle_sueldo(self):
        return json.loads(self.detalle_sueldo)

    def get_detalle_sueldo_total(self):
        total = 0
        detalle_sueldo = json.loads(self.detalle_sueldo)
        for record in detalle_sueldo:
            total += detalle_sueldo[record]
        return total

    def get_suma_graciosa(self):
        suma_graciosa = 0
        planilla_cese_id = self.env['hr.payslip'].search([
            ('employee_id', '=', self.employee_id.id),
            ('planilla_cese', '=', True)
        ])
        if not planilla_cese_id:
            print('No se encontró la boleta de cese del empleado')
        bongrac_id = planilla_cese_id.input_line_ids.filtered(
            lambda o: o.code == 'BONGRAC'
        )
        if bongrac_id:
            suma_graciosa = bongrac_id.amount
        return suma_graciosa

    def get_suma_antes_pension(self):
        vac = self.vacaciones_por_abonar_subtotal_monto
        sueldo = self.get_detalle_sueldo_total()
        graciosa = self.get_suma_graciosa()
        return vac + sueldo + graciosa
