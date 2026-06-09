# -*- coding: utf-8 -*-

import math

import dateutil.parser

from odoo import models, fields, api
from datetime import datetime, timedelta


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    year = fields.Char(string='Año', compute='_compute_year')
    renta_quinta_renta_bruta = fields.Float(string='Renta. Bruta', store=True, compute="compute_sheet")
    uit_anual = fields.Float(string='UIT', store=True, compute='compute_sheet', readonly=True)
    _uit_7 = fields.Float(string='7 UIT', store=True, compute='compute_sheet', readonly=True)
    renta_imponible = fields.Float(string='Renta Imponible', store=True, compute='compute_sheet', readonly=True)
    renta_tramo_1 = fields.Float(string='De 0 a 5 UIT (8%)', store=True, compute='compute_sheet', readonly=True)
    renta_tramo_2 = fields.Float(string='De 5 a 20 UIT (14%)', store=True, compute='compute_sheet', readonly=True)
    renta_tramo_3 = fields.Float(string='De 20 a 35 UIT (17%)', store=True, compute='compute_sheet', readonly=True)
    renta_tramo_4 = fields.Float(string='De 35 a 45 UIT (20%)', store=True, compute='compute_sheet', readonly=True)
    renta_tramo_5 = fields.Float(string='Más de 45 UIT (30%)', store=True, compute='compute_sheet', readonly=True)
    renta_quinta_renta_neta = fields.Float(string='Renta Neta', store=True, compute='compute_sheet', readonly=True)
    renta_quinta_impuesto_anual = fields.Float(string='Impuesto anual', store=True, compute='compute_sheet', readonly=True)
    renta_quinta_retencion_mensual = fields.Float(string='Retención Ene-Dic', store=True, compute='compute_sheet', readonly=True)
    renta_quinta_porcentaje = fields.Float(string='Porcentaje', store=True, compute='compute_sheet', readonly=True)

    sueldo_variado = fields.Boolean(string='Sueldo Variado')
    mes_variacion = fields.Integer(string='Mes de Variación')

    @api.depends('date_to')
    def _compute_year(self):
        for payslip in self:
            payslip.year = payslip.date_to.year

    # def compute_sheet(self):
    #     super(HrPayslip, self).compute_sheet()
    #     for payslip in self:
    #         if not payslip.employee_id:
    #             continue
    #
    #         # Verifica si el payslip cae en el rango de la otra empresa
    #         if payslip.employee_id.renta_quinta_rem_acumulada_otra_empresa > 0 and \
    #                 payslip.employee_id.renta_quinta_periodo_inicio and \
    #                 payslip.employee_id.renta_quinta_periodo_fin and \
    #                 payslip.employee_id.renta_quinta_periodo_inicio <= payslip.date_to <= payslip.employee_id.renta_quinta_periodo_fin:
    #             # Si está en el periodo de la otra empresa, se dejan los montos de renta en cero
    #             payslip.renta_quinta_renta_bruta = 0.0
    #             payslip.renta_imponible = 0.0
    #             payslip.renta_quinta_renta_neta = 0.0
    #             payslip.renta_quinta_impuesto_anual = 0.0
    #             payslip.renta_quinta_retencion_mensual = 0.0
    #             payslip.renta_tramo_1 = 0.0
    #             payslip.renta_tramo_2 = 0.0
    #             payslip.renta_tramo_3 = 0.0
    #             payslip.renta_tramo_4 = 0.0
    #             payslip.renta_tramo_5 = 0.0
    #             continue  # Salta a siguiente payslip
    #
    #         # Acumular renta bruta normal
    #         self.env['renta.quinta.categoria'].search([
    #             ('empleado.id', '=', payslip.employee_id.id),
    #             ('year', '=', payslip.year)
    #         ]).unlink()
    #         quinta_cat_wizard_id = self.env['renta.quinta.categoria.wizard'].create({
    #             'empleado_ids': [(4, payslip.employee_id.id)],
    #             'year': payslip.year,
    #         })
    #         quinta_cat_wizard_id.cargar_datos()
    #         renta_bruta_obj = self.env['renta.quinta.categoria'].search([
    #             ('empleado.id', '=', payslip.employee_id.id),
    #             ('year', '=', payslip.year)
    #         ])
    #         uit_obj = self.env['year.peru'].search([('year', '=', payslip.year)])
    #         uit = sum(uit_obj.mapped('uit'))
    #         payslip.uit_anual = uit
    #         payslip._uit_7 = uit * 7
    #         total_bruto = sum(renta_bruta_obj.mapped('totales'))
    #
    #         payslip.renta_quinta_renta_bruta = total_bruto
    #         payslip.renta_imponible = max(total_bruto - payslip._uit_7, 0.0)
    #
    #         cuadro_objs = self.env['renta.quinta.cuadro'].search(
    #             [('year', '=', payslip.year)], order='rango_desde')
    #         renta_neta = payslip.renta_imponible
    #         tramo = 1
    #         for cuadro_obj in cuadro_objs:
    #             if renta_neta > 0:
    #                 if renta_neta <= cuadro_obj.rango_hasta - cuadro_obj.rango_desde:
    #                     renta_tramo = renta_neta * cuadro_obj.porcentaje
    #                     payslip['renta_tramo_' + str(tramo)] = renta_tramo
    #                     break
    #                 else:
    #                     renta_tramo = (cuadro_obj.rango_hasta - cuadro_obj.rango_desde) * cuadro_obj.porcentaje
    #                     payslip['renta_tramo_' + str(tramo)] = renta_tramo
    #                     renta_neta -= cuadro_obj.rango_hasta - cuadro_obj.rango_desde
    #                     tramo += 1
    #         else:
    #             for i in range(tramo, 6):
    #                 payslip['renta_tramo_' + str(i)] = 0.0
    #
    #         payslip.renta_quinta_renta_neta = sum([
    #             payslip.renta_tramo_1, payslip.renta_tramo_2, payslip.renta_tramo_3,
    #             payslip.renta_tramo_4, payslip.renta_tramo_5
    #         ])
    #         payslip.renta_quinta_impuesto_anual = payslip.renta_quinta_renta_neta
    #
    #         # Descontar 5ta acumulada de otra empresa al impuesto anual
    #         if payslip.employee_id.renta_quinta_retencion_acumulada_otra_empresa > 0:
    #             payslip.renta_quinta_impuesto_anual -= payslip.employee_id.renta_quinta_retencion_acumulada_otra_empresa
    #             payslip.renta_quinta_impuesto_anual = max(payslip.renta_quinta_impuesto_anual, 0.0)
    #
    #         # Cálculo de retención mensual
    #         if payslip.date_to.month == 12:
    #             payslip.renta_quinta_retencion_mensual = payslip.get_renta_quinta_retencion_mensual_diciembre()
    #         else:
    #             payslip.renta_quinta_retencion_mensual = payslip.my_round(
    #                 payslip.renta_quinta_impuesto_anual / 12, 2
    #             )
    #
    #         # Validación adicional para evitar valores negativos
    #         if payslip.renta_quinta_retencion_mensual < 0:
    #             payslip.renta_quinta_retencion_mensual = 0.0
    #
    #     return super(HrPayslip, self).compute_sheet()

    def compute_sheet(self):
        super(HrPayslip, self).compute_sheet()
        for payslip in self:
            if payslip.employee_id:
                self.env['renta.quinta.categoria'].search([
                    ('empleado.id', '=', payslip.employee_id.id),
                    ('year', '=', payslip.year)
                ]).unlink()
                quinta_cat_wizard_id = self.env['renta.quinta.categoria.wizard'].create({
                    'empleado_ids': [(4, payslip.employee_id.id)],
                    'year': payslip.year,
                })
                quinta_cat_wizard_id.cargar_datos()
                renta_bruta_obj = self.env['renta.quinta.categoria'].search([
                    ('empleado.id', '=', payslip.employee_id.id),
                    ('year', '=', payslip.year)
                ])
                uit_obj = self.env['year.peru'].search([('year', '=', payslip.year)])
                uit = sum(uit_obj.mapped('uit'))
                payslip.uit_anual = uit
                payslip._uit_7 = uit * 7
                total_bruto = sum(renta_bruta_obj.mapped('totales'))

                # Sumar renta acumulada de otra empresa al total bruto
                if payslip.employee_id.renta_quinta_periodo_fin and payslip.date_to > payslip.employee_id.renta_quinta_periodo_fin:
                    total_bruto += payslip.employee_id.renta_quinta_rem_acumulada_otra_empresa

                payslip.renta_quinta_renta_bruta = total_bruto
                payslip.renta_imponible = total_bruto - payslip._uit_7
                cuadro_objs = self.env['renta.quinta.cuadro'].search(
                    [('year', '=', payslip.year)], order='rango_desde')
                renta_neta = payslip.renta_imponible
                tramo = 1
                for cuadro_obj in cuadro_objs:
                    if renta_neta > 0:
                        if renta_neta <= cuadro_obj.rango_hasta - cuadro_obj.rango_desde:
                            renta_tramo = renta_neta * cuadro_obj.porcentaje
                            payslip['renta_tramo_' + str(tramo)] = renta_tramo
                            break
                        else:
                            renta_tramo = (cuadro_obj.rango_hasta - cuadro_obj.rango_desde) * cuadro_obj.porcentaje
                            payslip['renta_tramo_' + str(tramo)] = renta_tramo
                            renta_neta -= cuadro_obj.rango_hasta - cuadro_obj.rango_desde
                            tramo += 1
                else:
                    for i in range(tramo, 6):
                        payslip['renta_tramo_' + str(i)] = 0.0
                payslip.renta_quinta_renta_neta = payslip.renta_tramo_1 + payslip.renta_tramo_2 + payslip.renta_tramo_3 + payslip.renta_tramo_4 + payslip.renta_tramo_5

                if payslip.employee_id.renta_quinta_retencion_acumulada_otra_empresa > 0:
                    payslip.renta_quinta_impuesto_anual = payslip.renta_quinta_renta_neta - payslip.employee_id.renta_quinta_retencion_acumulada_otra_empresa
                    payslip.renta_quinta_impuesto_anual = max(payslip.renta_quinta_impuesto_anual, 0.0)
                else:
                    payslip.renta_quinta_impuesto_anual = payslip.renta_quinta_renta_neta

            previous_month_impuesto_anual = 0.0
            if payslip.date_to.month > 1:
                previous_month_payslips = self.env['hr.payslip'].search([
                    ('employee_id', '=', payslip.employee_id.id),
                    ('date_to', '>=', payslip.date_to.replace(month=1, day=1)),
                    ('date_to', '<', payslip.date_to.replace(month=12, day=31)),
                ])
                if previous_month_payslips:
                    planillas_pasadas_ids = previous_month_payslips - payslip
                    previous_month_impuesto_anual = sum(planillas_pasadas_ids.line_ids.filtered(lambda x: x.code == 'RTA5TA').mapped('total'))

            if payslip.employee_id.renta_quinta_periodo_fin and payslip.date_to > payslip.employee_id.renta_quinta_periodo_fin:
                previous_month_impuesto_anual += payslip.employee_id.renta_quinta_retencion_acumulada_otra_empresa

            fch_inicio_ano = '{0}-01-01'.format(payslip.date_to.year)
            fch_inicio_ano = dateutil.parser.parse(fch_inicio_ano).date()
            sueldo_ids = payslip.contract_id.sueldo_ids.filtered(lambda x: x.fecha_inicio >= fch_inicio_ano and x.fecha_inicio <= payslip.date_to)
            if len(payslip.contract_id.sueldo_ids) > 1 and sueldo_ids:
                payslip.sueldo_variado = True
                payslip.mes_variacion = sueldo_ids[0].fecha_inicio.month

            if payslip.date_to.month == 12:
                payslip.renta_quinta_retencion_mensual = payslip.get_renta_quinta_retencion_mensual_diciembre()
            else:
                payslip.renta_quinta_retencion_mensual = payslip.get_renta_quinta_retencion_mensual(payslip.renta_quinta_impuesto_anual, previous_month_impuesto_anual, payslip.sueldo_variado, payslip.mes_variacion)

            # Borrar esto cuando Orlando defina que hacer si sale negativo
            if payslip.renta_quinta_retencion_mensual < 0:
                payslip.renta_quinta_retencion_mensual = 0.0

        return super(HrPayslip, self).compute_sheet()

    def get_renta_quinta_retencion_mensual(self, impuesto_anual, previous_month_impuesto_anual, sueldo_variado, mes_variacion):
        if sueldo_variado:
            fin_planilla = int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla'))
            previous_month_payslips = self.env['hr.payslip'].search([
                ('employee_id', '=', self.employee_id.id),
                ('date_to', '>=', self.date_to.replace(month=1, day=1)),
                ('date_to', '<', self.date_to.replace(month=mes_variacion, day=fin_planilla)),
            ])
            previous_month_impuesto_anual = sum(previous_month_payslips.line_ids.filtered(lambda x: x.code == 'RTA5TA').mapped('total'))
            return self.my_round((impuesto_anual - previous_month_impuesto_anual) / (12 - mes_variacion + 1), 2)
        else:
            return self.my_round(impuesto_anual / 12, 2) if impuesto_anual else 0.0

    def get_renta_quinta_retencion_mensual_diciembre(self):
        total = 0
        for x in range(1, 12):
            planilla_id = self.search([
                ('employee_id', '=', self.employee_id.id),
                ('date_to', '=', self.date_to.replace(month=x))
            ])
            if planilla_id:
                line_id = planilla_id.line_ids.filtered(lambda x: x.code == 'RTA5TA')
                if line_id:
                    total += line_id.total
        return self.my_round(self.renta_quinta_impuesto_anual - total,2)

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)
