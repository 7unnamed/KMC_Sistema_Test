# -*- coding: utf-8 -*-

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api


class SalaryAdvance(models.Model):
    _inherit = "salary.advance"

    venta_vacaciones = fields.Boolean('Venta de Vacaciones')

    def calcular_bono_destaque(self):
        inicio_planilla = int(self.env['ir.config_parameter'].sudo().get_param('inicio_planilla'))
        fch_inicio = (self.date - relativedelta(months=1)).replace(day=inicio_planilla)
        bono_destaque_ids = self.env['bono.destaque'].search([
            ('fecha', '>=', fch_inicio),
            ('fecha', '<=', self.date.replace(day=12)),
            ('name', '=', self.employee_id.id),
        ])
        bono_destaque = sum(bono_destaque_ids.mapped('monto'))
        if self.renta_sunat == 'RENTA_5TA':
            porcentaje = self.adelanto_id.por_bono / 100
            return bono_destaque * porcentaje
        else:
            return bono_destaque

    def calcular_vacaciones(self):
        if self.es_adelanto_vacaciones:
            leave_id = self.env['hr.leave'].search([
                ('employee_id', '=', self.employee_id.id),
                ('state', '=', 'validate'),
                ('vacaciones', '=', True),
                ('request_date_from', '=', self.date + relativedelta(days=1)),
            ], limit=1)
            if leave_id:
                sueldo = self.employee_id.contract_id.wage
                dias_vac = leave_id.number_of_days
                payslip_id = self.env['hr.payslip'].search([
                    ('employee_id', '=', self.employee_id.id),
                    # ('state', '=', 'done'),
                ], order='date_from desc', limit=1)
                rem_variable = sum(payslip_id.historico_ids.mapped('promedio'))
                rem_vacacional = self.my_round((sueldo + rem_variable) / 30 * dias_vac, 2)
                onp_afp = self.my_round(rem_vacacional * 0.13, 2)
                tot_ret = onp_afp
                self.sueldo_basico = sueldo
                self.rem_variable = rem_variable
                self.rem_vacacional = rem_vacacional
                self.onp_afp = onp_afp
                self.tot_ret = tot_ret
                self.importe_fijo = rem_vacacional - onp_afp

    # def get_fch_prestamo(self, inicio_planilla, fin_planilla):
    #     inicio_mes = self.date.replace(day=1)
    #     fin_mes = self.date.replace(day=15)
    #     return inicio_mes, fin_mes
