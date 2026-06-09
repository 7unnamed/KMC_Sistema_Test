# -*- coding: utf-8 -*-

import json

from odoo import models, fields, api


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    calculo_detallado_ids = fields.One2many(
        comodel_name='calculo.quinta.detallado',
        inverse_name='payslip_id',
        string='Calculo detallado',
    )
    retenciones_meses_anteriores = fields.Float(
        string='Retenciones meses anteriores',
    )

    def get_advac(self, adv_obj):
        if adv_obj.venta_vacaciones:
            return 0
        return super(HrPayslip, self).get_advac(adv_obj)

    def get_renta_quinta_retencion_mensual(self, impuesto_anual, previous_month_impuesto_anual, sueldo_variado, mes_variacion):
        # total = super(HrPayslip, self).get_renta_quinta_retencion_mensual(impuesto_anual, previous_month_impuesto_anual, sueldo_variado, mes_variacion)
        fin_planilla = int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla'))
        total = 0
        for x in range(1, 12):
            planilla_id = self.search([
                ('employee_id', '=', self.employee_id.id),
                ('date_to', '=', self.date_to.replace(day=fin_planilla, month=x))
            ])
            if planilla_id:
                line_id = planilla_id.line_ids.filtered(lambda x: x.code == 'RTA5TA')
                if line_id:
                    total += line_id.total
        self.retenciones_meses_anteriores = total
        meses = 13 - self.date_to.month
        total = self.my_round((self.renta_quinta_impuesto_anual - total) / meses, 2)
        porcentaje = 0
        self.calculo_detallado_ids = [(5, 0, 0)]
        for x in range(1, 6):
            tramo = 'renta_tramo_{0}'.format(x)
            if getattr(self, tramo):
                porcentaje = self.env['renta.quinta.cuadro'].search([
                    ('year', '=', str(self.date_to.year)),
                    ('tramo', '=', x),
                ]).porcentaje
        data = []
        vac = self.env.ref('hr_payroll_community.hr_rule_VAC')
        for line in self.line_ids:
            if line.salary_rule_id.usado_5ta:
                if line.salary_rule_id == vac:
                    basico = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_rule_basic')).total
                    vacaciones = self.line_ids.filtered(lambda x: x.salary_rule_id == vac).total
                    amount = basico + vacaciones - self.sueldo_nominal
                    importe = amount * porcentaje
                    if importe <= 0:
                        subtotal = 0
                    else:
                        subtotal = self.my_round(importe, 2)
                else:
                    amount = line.amount
                    subtotal = self.my_round(line.amount * porcentaje, 2)
                data.append((0, 0, {
                    'salary_rule_id': line.salary_rule_id.id,
                    'amount': amount,
                    'porcentaje': porcentaje,
                    'total': subtotal,
                }))
                total += subtotal
        self.calculo_detallado_ids = data
        return total

    @api.model
    def get_inputs(self, contracts, date_from, date_to):
        res = super(HrPayslip, self).get_inputs(contracts, date_from, date_to)
        fch_desde = date_to.replace(day=11)
        bono_destaque_ids = self.env['bono.destaque'].search([
            ('fecha', '>=', fch_desde),
            ('fecha', '<=', date_to),
            ('name', '=', contracts[0].employee_id.id),
        ])
        bono_destaque = sum(bono_destaque_ids.mapped('monto'))
        res += [{
            'code': 'BONOEXTRA2',
            'contract_id': contracts[0].id,
            'name': 'Bono por Destaque',
            'amount': bono_destaque,
        }]
        return res

    def lbs_get_grat_prom(self, employee_id, sub_total, sueldo_basico):
        return self.my_round(sueldo_basico / 6, 2)

    def lbs_grat_truca_dias_monto(self, sub_total, dias):
        return 0

    def lbs_detalle_sueldo(self, employee_id):
        detalle = ''
        if employee_id:
            planilla_cese_id = self.search([
                ('employee_id', '=', employee_id.id),
                ('planilla_cese', '=', True)
            ])
            # if not planilla_cese_id:
            #     print('No se encontró la boleta de cese del empleado')
            if planilla_cese_id:
                line_ids = planilla_cese_id.line_ids.filtered(
                     lambda o: o.total and
                               o.salary_rule_id in [
                                   self.env.ref('hr_payroll_community.hr_rule_basic'),
                                   self.env.ref('hr_payroll_community.hr_rule_HE001'),
                                   self.env.ref('hr_payroll_community.hr_salary_rule_overtime_4'),
                                   self.env.ref('hr_payroll_community.hr_salary_rule_overtime_5'),
                                   self.env.ref('hr_payroll_community.hr_rule_BONOPRD'),
                                   self.env.ref('hr_payroll_community.hr_rule_BONOHEXT'),
                                   self.env.ref('hr_payroll_community.hr_rule_BONOMOV'),
                                   self.env.ref('hr_payroll_community.hr_rule_BONOFER'),
                                   self.env.ref('hr_payroll_community.hr_rule_BONOMDI'),
                                   self.env.ref('mosel_custom.hr_rule_BONOUSOT'),
                               ]
                )
                if line_ids:
                    detalle = {}
                    for line in line_ids:
                        detalle[line.name.upper()] = line.total
                if detalle:
                    detalle = json.dumps(detalle)
        return detalle

    def get_detalle_sueldo_total(self, emp_id):
        total = 0
        lbs_detalle_sueldo = self.lbs_detalle_sueldo(emp_id)
        if lbs_detalle_sueldo:
            detalle_sueldo = json.loads(lbs_detalle_sueldo)
            for record in detalle_sueldo:
                total += detalle_sueldo[record]
        return total

    def get_suma_graciosa(self, emp_id):
        suma_graciosa = 0
        planilla_cese_id = self.env['hr.payslip'].search([
            ('employee_id', '=', emp_id.id),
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

    def lbs_vac_trunca_afp_monto(self, vacaciones_por_abonar_subtotal_monto, porcentaje_afp, emp_id):
        vac = vacaciones_por_abonar_subtotal_monto
        sueldo = self.get_detalle_sueldo_total(emp_id)
        graciosa = self.get_suma_graciosa(emp_id)
        nuevo_monto = vac + sueldo + graciosa
        return self.my_round((nuevo_monto * porcentaje_afp), 2)

    def lbs_vac_trunca_total_monto(self, vacaciones_por_abonar_subtotal_monto, vacaciones_por_abonar_afp_monto, emp_id):
        vac = vacaciones_por_abonar_subtotal_monto
        sueldo = self.get_detalle_sueldo_total(emp_id)
        graciosa = self.get_suma_graciosa(emp_id)
        nuevo_monto = vac + sueldo + graciosa
        return self.my_round((nuevo_monto - vacaciones_por_abonar_afp_monto), 2)



class CalculoQuintaDetallado(models.Model):
    _name = 'calculo.quinta.detallado'

    payslip_id = fields.Many2one(
        comodel_name='hr.payslip',
        string='Planilla',
    )
    salary_rule_id = fields.Many2one(
        comodel_name='hr.salary.rule',
        string='Regla'
    )
    amount = fields.Float(string='Importe')
    porcentaje = fields.Float(string='Porcentaje (%)')
    total = fields.Float(string='Total')
