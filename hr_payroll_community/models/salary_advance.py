# -*- coding: utf-8 -*-

import io
import base64
import math
import calendar
import xlsxwriter
import pytz

from dateutil.relativedelta import relativedelta
from decimal import Decimal, ROUND_HALF_UP

from odoo import fields, models, api
from odoo.exceptions import UserError

MESES = {
    1: 'ENE',
    2: 'FEB',
    3: 'MAR',
    4: 'ABR',
    5: 'MAY',
    6: 'JUN',
    7: 'JUL',
    8: 'AGO',
    9: 'SEP',
    10: 'OCT',
    11: 'NOV',
    12: 'DIC',
}


class SalaryAdvance(models.Model):
    _name = "salary.advance"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Adelanto de Sueldo"

    @api.depends('adelanto_id')
    def _compute_mostrar_adicionales(self):
        for record in self:
            record.mostrar_bono_destaque = record.adelanto_id.incluir_bono
            record.mostrar_adelentos_mes = record.adelanto_id.incluir_adelanto
            record.mostrar_prestamos_mes = record.adelanto_id.incluir_prestamo

    def _default_adelanto_id(self):
        if self.env.context.get('adelanto_quincena', False):
            return self.env.ref('hr_payroll_community.tipo_adelanto_qui').id
        return self.env.ref('hr_payroll_community.tipo_adelanto_vac').id

    name = fields.Char(
        string='Adelanto',
        default='ADE/',
    )
    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Colaborador',
    )
    identification_id = fields.Char(string='DNI')
    banco = fields.Char(string='Banco')
    cuenta = fields.Char(string='Cuenta')
    cci = fields.Char(string='CCI')
    date = fields.Date(
        string='Fecha',
        default=fields.Date.context_today,
    )
    reason = fields.Text(string='Motivo')
    adelanto_id = fields.Many2one(
        comodel_name='tipo.adelanto',
        string='Tipo de adelanto',
        default=_default_adelanto_id,
        domain=lambda self: [('id', '!=', self.env.ref('hr_payroll_community.tipo_adelanto_qui').id)]
    )
    tipo_importe = fields.Selection([
        ('porcentaje', 'Porcentaje'),
        ('fijo', 'Monto fijo'),
    ], string='Tipo importe', default='porcentaje')
    importe_por = fields.Float(string='Importe (%)')
    importe_fijo = fields.Monetary(string='Importe (S/.)')
    bono_destaque = fields.Monetary(string='Bono Destaque')
    total = fields.Monetary(string='Total')
    contract_id = fields.Many2one(
        comodel_name='hr.contract',
        string='Contrato',
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.user.company_id.currency_id,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.user.company_id,
    )
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('submit', 'Registrado'),
        ('approve', 'Aprobado RRHH'),
        ('cancel', 'Cancelado'),
        ('reject', 'Rechazado')
    ], string='Estado', default='draft', track_visibility='onchange', copy=False)
    periodo = fields.Selection([
        ('primera_quincena', 'Primera quincena'),
        ('segunda_quincena', 'Segunda quincena'),
    ], string='Periodo')
    dias_ausencias = fields.Integer(string='Días de ausencias')
    horas_ausencias = fields.Float(string='Horas de ausencias')
    es_adelanto_quincena = fields.Boolean(string='Es adelanto quincena')
    subtotal = fields.Monetary(string='Subtotal')
    adelentos_mes = fields.Monetary(string='Adelantos de sueldo')
    prestamos_mes = fields.Monetary(string='Prestamos')
    mostrar_bono_destaque = fields.Boolean(
        string='Mostrar bono destaque',
        compute='_compute_mostrar_adicionales',
    )
    mostrar_adelentos_mes = fields.Boolean(
        string='Mostrar bono destaque',
        compute='_compute_mostrar_adicionales',
    )
    mostrar_prestamos_mes = fields.Boolean(
        string='Mostrar bono destaque',
        compute='_compute_mostrar_adicionales',
    )
    renta_sunat = fields.Selection(selection=[
        ('RENTA_5TA', '5ta Categoría'),
        ('RENTA_4TA', '4ta Categoría'),
    ], string='Tipo Renta')

    es_adelanto_vacaciones = fields.Boolean(string='Es adelanto vacaciones')
    sueldo_basico = fields.Monetary(string='Sueldo básico')
    asignacion_familiar = fields.Monetary(string='Asignacion familiar')
    rem_variable = fields.Monetary(string='Rem. variables')
    rem_vacacional = fields.Monetary(string='Rem. vacacional')
    onp_afp = fields.Monetary(string='ONP / AFP')
    quinta_cat = fields.Monetary(string='Renta 5ta cat.')
    tot_ret = fields.Monetary(string='Total retenciones')

    es_adelanto_gratificacion = fields.Boolean(string='Es adelanto gratifacion')
    prom_ho_ext = fields.Monetary(string='Prom. HE')
    prom_bon = fields.Monetary(string='Prom. Bonificación')
    base_imponible = fields.Monetary(string='Base imponible')
    mes = fields.Integer(string='Mes', default=6)
    fraccion = fields.Float(string='Fracción')
    base_imponible_f = fields.Monetary(string='Base imponible F')
    factor_dia = fields.Float(string='Factor día')
    monto_descontar = fields.Monetary(string='Monto a descontar')
    nueva_base_imp = fields.Monetary(string='Nueva base imponible')
    bonif_ext = fields.Monetary(string='Bonif. extraord.')
    ret_judicial = fields.Monetary(string='Ret. Judicial')
    ade_grat = fields.Monetary(string='Ade. Gratificación')

    @api.onchange('date', 'employee_id', 'adelanto_id')
    def _onchange_datos_principales(self):
        self.dias_ausencias = 0
        self.horas_ausencias = 0
        self.identification_id = False
        self.contract_id = False
        self.bono_destaque = 0
        self.prestamos_mes = 0
        self.ret_judicial = 0

        if self.date:
            if self.date.day <= 15:
                self.periodo = 'primera_quincena'
            else:
                self.periodo = 'segunda_quincena'

        if self.employee_id:
            self.identification_id = self.employee_id.identification_id
            self.renta_sunat = self.employee_id.renta_sunat
            self.contract_id = self.employee_id.contract_id
            bank_id = self.employee_id.bank_account_ids.filtered(
                lambda x: x.hr_tipo_cuenta == 'AHORRO' and
                          x.hr_tipo_mov == 'SUELDO'
            )
            if bank_id:
                bank_id = bank_id[0]
                self.banco = bank_id.bank_id.name
                self.cuenta = bank_id.acc_number
                self.cci = bank_id.acc_cii

        if self.date and self.employee_id:
            inicio_mes = self.date.replace(day=1)
            quincena_mes = self.date.replace(day=15)
            dominio = [
                '&', '&',
                ('employee_id', '=', self.employee_id.id),
                ('state', '=', 'validate'),
                '|', '|', '|',
                '&', '&',
                ('request_date_from', '>=', inicio_mes),
                ('request_date_from', '<=', quincena_mes),
                ('request_date_to', '>=', quincena_mes),
                '&', '&',
                ('request_date_from', '<=', inicio_mes),
                ('request_date_to', '>=', inicio_mes),
                ('request_date_to', '<=', quincena_mes),
                '&', '&', '&',
                ('request_date_from', '>=', inicio_mes),
                ('request_date_from', '<=', quincena_mes),
                ('request_date_to', '>=', inicio_mes),
                ('request_date_to', '<=', quincena_mes),
                '&',
                ('request_date_from', '<=', inicio_mes),
                ('request_date_to', '>=', quincena_mes),
            ]

            self.es_adelanto_quincena = self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_qui')
            if self.es_adelanto_quincena:
                dominio.insert(2, '&')
                dominio.insert(3, ('holiday_status_id.considerar_adelanto_quincena', '=', True))

            leave_tot_ids = self.env['hr.leave'].search(dominio)

            tot_dias_ausencias = 0
            for leave_id in leave_tot_ids.filtered(lambda x: x.holiday_status_id.request_unit == 'day'):
                if leave_id.request_date_from >= inicio_mes and leave_id.request_date_from <= quincena_mes and leave_id.request_date_to >= quincena_mes:
                    tot_dias_ausencias += relativedelta(quincena_mes, leave_id.request_date_from).days + 1
                elif leave_id.request_date_from <= inicio_mes and leave_id.request_date_to >= inicio_mes and leave_id.request_date_to <= quincena_mes:
                    tot_dias_ausencias += relativedelta(leave_id.request_date_to, inicio_mes).days + 1
                elif leave_id.request_date_from >= inicio_mes and leave_id.request_date_from <= quincena_mes and leave_id.request_date_to >= inicio_mes and leave_id.request_date_to <= quincena_mes:
                    tot_dias_ausencias += relativedelta(leave_id.request_date_to, leave_id.request_date_from).days + 1
                elif leave_id.request_date_from <= inicio_mes and leave_id.request_date_to >= quincena_mes:
                    tot_dias_ausencias += relativedelta(quincena_mes, inicio_mes).days + 1

            if self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_vac'):
                leave_id = self.env['hr.leave'].search([
                    ('employee_id', '=', self.employee_id.id),
                    ('state', '=', 'validate'),
                    ('vacaciones', '=', True),
                    ('request_date_from', '=', self.date + relativedelta(days=1)),
                ], limit=1)
                if leave_id:
                    tot_dias_ausencias = leave_id.number_of_days
                else:
                    tot_dias_ausencias = 0

            self.dias_ausencias = tot_dias_ausencias
            self.horas_ausencias = sum(leave_tot_ids.filtered(
                lambda x: x.holiday_status_id.request_unit == 'hour'
            ).mapped('number_of_hours_display'))

        if self.employee_id and self.adelanto_id and self.adelanto_id.incluir_bono:
            self.bono_destaque = self.calcular_bono_destaque()

        if self.employee_id and self.adelanto_id and self.date and self.adelanto_id.incluir_adelanto:
            porcentaje = self.adelanto_id.por_adelanto / 100
            inicio_mes = self.date.replace(day=1)
            fin_mes = inicio_mes + relativedelta(months=1, days=-1)
            advance_ids = self.env['salary.advance'].search([
                ('employee_id', '=', self.employee_id.id),
                ('state', '=', 'approve'),
                ('date', '>=', inicio_mes),
                ('date', '<=', fin_mes),
                ('adelanto_id', '!=', self.env.ref('hr_payroll_community.tipo_adelanto_qui').id)
            ])
            self.adelentos_mes = sum(advance_ids.mapped('total')) * porcentaje

        if self.employee_id and self.adelanto_id and self.date and self.adelanto_id.incluir_prestamo:
            porcentaje = self.adelanto_id.por_prestamo / 100
            inicio_planilla = int(self.env['ir.config_parameter'].sudo().get_param('inicio_planilla'))
            fin_planilla = int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla'))
            # inicio_mes, fin_mes = self.get_fch_prestamo(inicio_planilla, fin_planilla)
            if self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_qui'):
                inicio_mes = self.date.replace(day=1)
                fin_mes = self.date.replace(day=15)
            else:
                if self.date.day <= fin_planilla:
                    inicio_mes = self.date.replace(day=inicio_planilla) - relativedelta(months=1)
                    fin_mes = self.date.replace(day=fin_planilla)
                else:
                    inicio_mes = self.date.replace(day=inicio_planilla)
                    fin_mes = self.date.replace(day=fin_planilla) + relativedelta(months=1)
            loan_line_ids = self.env['hr.loan.line'].search([
                ('loan_id.employee_id', '=', self.employee_id.id),
                ('loan_id.state', '=', 'approve'),
                ('date', '>=', inicio_mes),
                ('date', '<=', fin_mes),
            ])
            self.prestamos_mes = sum(loan_line_ids.mapped('amount')) * porcentaje

        self.es_adelanto_vacaciones = self.adelanto_id.id == self.env.ref('hr_payroll_community.tipo_adelanto_vac').id
        if self.es_adelanto_vacaciones:
            self.tipo_importe = 'fijo'
            self.importe_fijo = 0
            self.importe_por = 0
            self.calcular_vacaciones()
        else:
            self.es_adelanto_gratificacion = self.adelanto_id.id == self.env.ref('hr_payroll_community.tipo_adelanto_gra').id
            if self.es_adelanto_gratificacion and self.date and self.employee_id and self.adelanto_id:
                self.tipo_importe = 'fijo'
                self.importe_fijo = 0
                self.importe_por = 0
                self.calcular_gratificacion()
            else:
                self._onchange_importe_por()

    def calcular_bono_destaque(self):
        porcentaje = self.adelanto_id.por_bono / 100
        bono_destaque = self.employee_id.bono_destaque
        return bono_destaque * porcentaje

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
                asignacion_familiar = 0
                if self.employee_id.asignacion_familiar:
                    # Obtén el valor de 'asignacion_familiar' desde ir.config_parameter
                    asignacion_familiar = float(
                        self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=0.0)
                    )
                dias_vac = leave_id.number_of_days
                fin_planilla = int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla'))

                ultimo_dia = calendar.monthrange(self.date.year, self.date.month)[1]
                if self.date.day == ultimo_dia:
                    fch_adelanto = self.date.replace(day=fin_planilla)
                    payslip_id = self.env['hr.payslip'].search([
                        ('employee_id', '=', self.employee_id.id),
                        ('date_to', '=', fch_adelanto),
                        # ('state', '=', 'done'),
                    ])
                else:
                    fch_adelanto = self.date.replace(day=fin_planilla) - relativedelta(months=1)
                    payslip_id = self.env['hr.payslip'].search([
                        ('employee_id', '=', self.employee_id.id),
                        ('date_to', '=', fch_adelanto),
                        # ('state', '=', 'done'),
                    ])
                tipo_rem_variable = self.env['ir.config_parameter'].sudo().get_param('tipo_rem_variable')
                # usar la planilla que no tenga descanso por maternidad
                paysilp_sin_maternidad_id = payslip_id
                maternidad_leave_ids = self.env['hr.leave'].search([
                    ('holiday_status_id.code', 'in', ['ANA', 'DNA']),
                    ('request_date_from', '>=', '{0}-01-01'.format(payslip_id.date_to.year)),
                    ('request_date_to', '<=', '{0}-12-31'.format(payslip_id.date_to.year)),
                    ('employee_id', '=', self.employee_id.id)
                ], order='request_date_from asc')
                if maternidad_leave_ids:
                    maternidad_leave_id = maternidad_leave_ids[0]
                    payslip_primera_maternidad_id = self.env['hr.payslip'].search([
                        ('employee_id', '=', self.employee_id.id),
                        ('date_from', '<', maternidad_leave_id.request_date_from),
                        ('date_to', '>=', maternidad_leave_id.request_date_from),
                        # ('state', '=', 'done'),
                    ])
                    if payslip_primera_maternidad_id:
                        paysilp_sin_maternidad_id = payslip_primera_maternidad_id
                    else:
                        # el descanso de maternidad empieza el mismo dia que la planilla
                        payslip_primera_maternidad_id = self.env['hr.payslip'].search([
                            ('employee_id', '=', self.employee_id.id),
                            ('date_from', '=', maternidad_leave_id.request_date_from - relativedelta(months=1)),
                            # ('state', '=', 'done'),
                        ])
                        if payslip_primera_maternidad_id:
                            paysilp_sin_maternidad_id = payslip_primera_maternidad_id

                if tipo_rem_variable == 'regla':
                    rule_hhee_id = self.env.ref('hr_payroll_community.hr_rule_HE001')
                    rem_variable = self.my_round(sum(paysilp_sin_maternidad_id.historico_ids.filtered(
                        lambda x: x.salary_rule_id in [paysilp_sin_maternidad_id.company_id.rem_variable_id, rule_hhee_id]
                    ).mapped('promedio')),2)
                else:
                    rem_variable = self.my_round(sum(paysilp_sin_maternidad_id.historico_ids.mapped('promedio')),2)
                rem_vacacional = self.my_round((sueldo + asignacion_familiar + rem_variable) / 30 * dias_vac, 2)
                quinta_cat = self.obtener_quinta_cat(payslip_id, dias_vac, rem_vacacional)
                onp_afp = self.my_round(rem_vacacional * 0.14, 2) if self.employee_id.sistema_pension in ['afp', 'onp'] else 0
                self.prestamos_mes = self.prestamos_mes / 30 * dias_vac
                if self.employee_id.retjudp:
                    self.ret_judicial = rem_vacacional * self.employee_id.retjudp_monto / 100
                elif self.employee_id.retjudm:
                    self.ret_judicial = self.employee_id.retjudm_monto
                tot_ret = onp_afp + quinta_cat + self.prestamos_mes + self.ret_judicial
                self.sueldo_basico = sueldo
                self.asignacion_familiar = asignacion_familiar
                self.rem_variable = rem_variable
                self.rem_vacacional = rem_vacacional
                self.onp_afp = onp_afp
                print(self.onp_afp, onp_afp)
                self.quinta_cat = quinta_cat
                self.tot_ret = tot_ret
                self.importe_fijo = rem_vacacional - onp_afp - quinta_cat - self.ret_judicial

    def obtener_quinta_cat(self, payslip_id, dias_vac, rem_vacacional):
        quinta_cat = payslip_id.line_ids.filtered(
            lambda x: x.salary_rule_id == self.env.ref('renta_quinta_categoria.hr_rule_RTA5TA')
        )
        if quinta_cat:
            quinta_cat = quinta_cat.total / 30 * dias_vac
        else:
            quinta_cat = 0
        return quinta_cat

    def calcular_gratificacion(self):
        sueldo = self.employee_id.contract_id.wage
        self.sueldo_basico = sueldo
        asignacion_familiar = 0
        if self.employee_id.asignacion_familiar:
            # Obtén el valor de 'asignacion_familiar' desde ir.config_parameter
            asignacion_familiar = float(
                self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=0.0)
            )
        self.asignacion_familiar = asignacion_familiar
        payslip_id = self.env['hr.payslip'].search([
            ('employee_id', '=', self.employee_id.id),
            # ('state', '=', 'done'),
        ], order='date_from desc', limit=1)
        promedio_bon = sum(payslip_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'bono').mapped('promedio'))
        promedio_hor = sum(payslip_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'hora').mapped('promedio'))
        self.prom_ho_ext = promedio_hor
        self.prom_bon = promedio_bon
        print(self.prom_bon,self.prom_ho_ext)
        base_imponible = sueldo + asignacion_familiar + promedio_bon + promedio_hor
        self.base_imponible = base_imponible
        fch_inicio_grati = self.date.replace(month=7, day=1) if self.date.month == 12 else self.date.replace(month=1, day=1)
        fch_fin_grati = self.date.replace(month=12, day=31) if self.date.month == 12 else self.date.replace(month=6, day=30)
        if payslip_id.contract_id.first_contract_date > fch_inicio_grati:
            dias = calendar.monthrange(self.date.year, payslip_id.contract_id.first_contract_date.month)[1] - payslip_id.contract_id.first_contract_date.day + 1
            r = relativedelta(fch_fin_grati, payslip_id.contract_id.first_contract_date + relativedelta(days=dias - 1))
            meses = r.months
            if r.days == 30:
                meses += 1
            if dias == 30:
                meses += 1
                dias = 0
            fracc = meses + dias/30
            base_imponible_f = self.my_round(base_imponible / 6 * fracc, 2)
        else:
            fracc = 6
            base_imponible_f = self.my_round(base_imponible, 2)
        self.fraccion = fracc
        self.base_imponible_f = base_imponible_f
        # Inasistencias
        inasistencias = 0
        for x in range(0, 6):
            planilla_anterior = self.env['hr.payslip'].search([
                ('employee_id', '=', self.employee_id.id),
                ('date_from', '=', payslip_id.date_from - relativedelta(months=x)),
            ], order='date_from desc', limit=1)
            if planilla_anterior:
                inasistencias += planilla_anterior.line_ids.filtered(lambda x: x.code == 'INASISTD').total
        self.dias_ausencias = int(inasistencias)
        factor_dia = self.my_round(base_imponible_f / 180, 2)
        self.factor_dia = factor_dia
        monto_descontar = self.my_round(factor_dia * int(inasistencias), 2)
        self.monto_descontar = monto_descontar
        nueva_base_imp = self.my_round(base_imponible_f - monto_descontar, 2)
        self.nueva_base_imp = nueva_base_imp
        bonif_ext = self.obtener_bonif_ext(nueva_base_imp)
        self.bonif_ext = bonif_ext
        total = self.my_round(nueva_base_imp + bonif_ext, 2)
        ret_judicial = 0
        if self.employee_id.retjudp:
            ret_judicial = self.my_round(total * self.employee_id.retjudp_monto / 100, 2)
            total = self.my_round(total - ret_judicial, 2)
        if self.employee_id.retjudm:
            ret_judicial = self.employee_id.retjudm_monto
            total = self.my_round(total - ret_judicial, 2)
        self.ret_judicial = ret_judicial
        ade_grat = 0
        if self.date.month == 12:
            fch_inicial = self.date.replace(month=8, day=1)
            fch_final = self.date.replace(month=12, day=31)
        else:
            fch_inicial = self.date.replace(month=1, day=1)
            fch_final = self.date.replace(month=7, day=31)
        advance_ids = self.env['salary.advance'].search([
            ('employee_id', '=', self.employee_id.id),
            ('adelanto_id.code', '=', 'ADSUEG'),
            ('state', '=', 'approve'),
            ('date', '>=', fch_inicial),
            ('date', '<=', fch_final),
        ])
        if advance_ids:
            ade_grat = sum(advance_ids.mapped('total'))
        self.ade_grat = ade_grat
        total = self.my_round(total - ade_grat, 2)
        self.importe_fijo = total
        self.total = total

    def obtener_bonif_ext(self, nueva_base_imp):
        if self.employee_id.eps:
            return self.my_round(nueva_base_imp * 0.0675, 2)
        return self.my_round(nueva_base_imp * 0.09, 2)

    @api.onchange('tipo_importe')
    def _onchange_tipo_importe(self):
        self.importe_fijo = 0
        if self.tipo_importe == 'fijo':
            self.importe_por = 0

    @api.onchange('importe_por')
    def _onchange_importe_por(self):
        if self.tipo_importe == 'porcentaje':
            self.importe_fijo = 0
            if self.importe_por and self.contract_id:
                if self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_qui'):
                    if self.date.replace(day=1) < self.contract_id.first_contract_date < self.date:
                        importe_fijo = self.contract_id.wage * self.importe_por / 100
                        dias_trabajados = (self.date - self.contract_id.first_contract_date).days + 1
                        self.importe_fijo = importe_fijo / 15 * dias_trabajados
                    else:
                        self.importe_fijo = self.contract_id.wage * self.importe_por / 100
                else:
                    self.importe_fijo = self.contract_id.wage * self.importe_por / 100

    @api.onchange('importe_fijo', 'bono_destaque')
    def _onchange_total(self):
        if self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_qui'):
            if self.date and self.contract_id and self.date.replace(day=1) < self.contract_id.first_contract_date < self.date:
                dias_trabajados = (self.date - self.contract_id.first_contract_date).days + 1
                self.subtotal = self.importe_fijo / dias_trabajados * (dias_trabajados - self.dias_ausencias)
            else:
                self.subtotal = self.importe_fijo / 15 * (15 - self.dias_ausencias)
        else:
            self.subtotal = self.importe_fijo
        if self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_qui'):
            self.total = self.my_round(self.subtotal + self.bono_destaque - self.adelentos_mes - self.prestamos_mes, 0)
        else:
            self.total = self.subtotal + self.bono_destaque - self.adelentos_mes - self.prestamos_mes

    def submit_to_manager(self):
        self.revisar_campos()
        self.state = 'submit'

    def cancel(self):
        self.state = 'cancel'

    def reject(self):
        self.state = 'reject'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].get('salary.advance.seq') or ' '
        return super(SalaryAdvance, self).create(vals_list)

    def approve_request(self):
        for record in self:
            record.revisar_campos()
            record.state = 'approve'

    def revisar_campos(self):
        if self.importe_fijo <= 0:
            raise UserError('El importe del adelanto del sueldo debe ser mayor a cero.')
        if self.total < 0:
            raise UserError('El monto total del adelanto de sueldo no debe ser negativo.')
        inicio_mes = self.date.replace(day=1)
        fin_mes = inicio_mes + relativedelta(months=1, days=-1)
        advance_ids = self.env['salary.advance'].search([
            ('employee_id', '=', self.employee_id.id),
            ('state', '=', 'approve'),
            ('date', '>=', inicio_mes),
            ('date', '<=', fin_mes),
        ])
        # total_adelanto_mes = sum(advance_ids.mapped('total'))
        # if total_adelanto_mes > self.employee_id.contract_id.wage:
        #     raise UserError("El monto total de adelantos de sueldo del mes no puede ser mayor al sueldo del colaborador.")
        payslip_id = self.env['hr.payslip'].search([
            ('employee_id', '=', self.employee_id.id),
            ('state', '=', 'done'),
            ('date_from', '<=', self.date),
            ('date_to', '>=', self.date)
        ])
        if payslip_id:
            raise UserError("No se puede procesar este adelanto de sueldo debido a que la planilla de este mes ya esta cerrada.")

    def my_round(self, n, ndigits):
        if ndigits == 0:
            precision = "0"
        else:
            precision = "0.{}1".format(''.join(['0' for _ in range(ndigits - 1)]))
        return float(Decimal(str(n)).quantize(Decimal(precision), rounding=ROUND_HALF_UP))
        # part = n * 10 ** ndigits
        # delta = part - int(part)
        # if delta >= 0.5 or -0.5 < delta <= 0:
        #     part = math.ceil(part)
        # else:
        #     part = math.floor(part)
        # return part / (10 ** ndigits)

    def exportar_interbank(self):
        salary_advance_ids = self.filtered(lambda x: x.state == 'approve')

        txt_cabecera = '{0:40}{1:14}{2:9}{3:36}{4:5}\r\n'.format(
            '0104',
            fields.Datetime.context_timestamp(self, fields.Datetime.now()).strftime('%Y%m%d%H%M%S'),
            '',
            '000003000000000225700000000000000000',
            'MC001',
        )
        txt_detalle = ''
        for salary_advance_id in salary_advance_ids:
            try:
                txt_detalle += '{0:2}{1:8}{2:42}{3:2}{4:015d}{5:1}{6:7}{7:13}{8:10}{9:3}{10:8}{11:7}{12:20}{13:20}{14:22}{15:015d}\r\n'.format(
                    '02',
                    salary_advance_id.employee_id.identification_id[:8] if salary_advance_id.employee_id.identification_id else '',
                    '',
                    '01',
                    int(self.my_round(salary_advance_id.total, 2) * 100),
                    '',
                    '0900201',
                    salary_advance_id.cuenta[:13] if salary_advance_id.cuenta else '',
                    '',
                    'P01',
                    salary_advance_id.employee_id.identification_id[:8] if salary_advance_id.employee_id.identification_id else '',
                    '',
                    salary_advance_id.employee_id.name[:20] if salary_advance_id.employee_id.name else '',
                    salary_advance_id.employee_id.name[20:40] if salary_advance_id.employee_id.name else '',
                    '',
                    0,
                )
            except:
                print('')

        txt_total = '{0}{1}'.format(txt_cabecera, txt_detalle)

        output = io.BytesIO(io.StringIO(txt_total).read().encode('utf8'))
        archivo_temporal_id = self.env['archivo.temporal'].create({
            'filecontent': base64.b64encode(output.read()),
        })
        filename_field = 'Interbank'

        if archivo_temporal_id.filecontent:
            return {
                'res_model': 'ir.actions.act_url',
                'type': 'ir.actions.act_url',
                'target': 'new',
                'url': (
                    'web/content/?model=archivo.temporal'
                    '&id={0}'
                    '&filename_field={1}'
                    '&field=filecontent'
                    '&download=true'
                    '&filename={1}.txt'.format(
                        archivo_temporal_id.id,
                        filename_field
                    )
                ),
            }
        else:
            raise UserError('Hubo un error en la descarga')

    def exportar_bcp(self):
        salary_advance_ids = self.filtered(lambda x: x.state == 'approve')
        fch_actual = pytz.utc.localize(fields.Datetime.now()).astimezone(pytz.timezone(self.env.user.tz)).date()

        txt_cabecera = '{0:1}{1:6}{2:4}{3:2}{4:2}{5:1}{6:1}{7:4}{8:13}{9:7}{10:17}{11:40}{12:15}\r\n'.format(
            '1',
            '000033',
            str(fch_actual.year).zfill(4),
            str(fch_actual.month).zfill(2),
            str(fch_actual.day).zfill(2),
            'X',
            'C',
            '0001',
            '1931636906002',
            '',
            str(self.my_round(sum(salary_advance_ids.mapped('total')), 2)).zfill(17),
            '1ERA QUINCENA',
            '001393721174462',
        )
        txt_detalle = ''
        tipo_doc = ''
        tipo_dni_id = self.env.ref('l10n_pe.it_DNI')
        tipo_ce_id = self.env.ref('l10n_latam_base.it_fid')
        for salary_advance_id in salary_advance_ids:
            importe = self.my_round(salary_advance_id.total, 2)
            nombre_empleado = '{0} {1} {2}'.format(
                salary_advance_id.employee_id.nombres,
                salary_advance_id.employee_id.primer_apellido,
                salary_advance_id.employee_id.segundo_apellido,
            )
            if salary_advance_id.employee_id.identification_type_id == tipo_dni_id:
                tipo_doc = '1'
            if salary_advance_id.employee_id.identification_type_id == tipo_ce_id:
                tipo_doc = '3'
            num_doc = salary_advance_id.employee_id.identification_id[:15] if salary_advance_id.employee_id.identification_id else ''
            ref1 = 'Referencia Beneficiario {0}'[:40].format(num_doc)
            ref2 = 'Ref Emp {0}'[:20].format(num_doc)
            txt_detalle += '{0:1}{1:1}{2:14}{3:6}{4:1}{5:15}{6:75}{7:40}{8:20}{9:4}{10:17}{11:1}\r\n'.format(
                '2',
                'A',
                salary_advance_id.cuenta[:14] if salary_advance_id.cuenta else '',
                '',
                tipo_doc,
                num_doc,
                nombre_empleado[:75] if nombre_empleado else '',
                ref1,
                ref2,
                '0001',
                str(self.my_round(importe, 2)).zfill(17),
                'S',
            )

        txt_total = '{0}{1}'.format(txt_cabecera, txt_detalle)

        output = io.BytesIO(io.StringIO(txt_total).read().encode('utf8'))
        archivo_temporal_id = self.env['archivo.temporal'].create({
            'filecontent': base64.b64encode(output.read()),
        })
        filename_field = 'BCP'

        if archivo_temporal_id.filecontent:
            return {
                'res_model': 'ir.actions.act_url',
                'type': 'ir.actions.act_url',
                'target': 'new',
                'url': (
                    'web/content/?model=archivo.temporal'
                    '&id={0}'
                    '&filename_field={1}'
                    '&field=filecontent'
                    '&download=true'
                    '&filename={1}.txt'.format(
                        archivo_temporal_id.id,
                        filename_field
                    )
                ),
            }
        else:
            raise UserError('Hubo un error en la descarga')

    def generar_pago(self):
        identification_type_id = self.env['l10n_latam.identification.type'].search([
            ('l10n_pe_vat_code', '=', '1')
        ], limit=1)
        for record in self:
            vat = record.employee_id.identification_id
            if not vat:
                raise UserError('El empleado {0} no tiene configurado el numero de documento'.format(record.employee_id.name))
            partner_id = record.env['res.partner'].search([
                ('vat', '=', vat),
                ('type', '=', 'contact'),
            ])
            if len(partner_id) > 1:
                raise UserError('Existe más de 1 contacto con el número de documento {0}'.format(vat))
            if not partner_id:
                partner_id = record.env['res.partner'].create({
                    'name': record.employee_id.name,
                    'vat': record.employee_id.identification_id,
                    'type': 'contact',
                    'l10n_latam_identification_type_id': record.employee_id.identification_type_id.id if record.employee_id.identification_type_id else identification_type_id.id,
                })
            for bank in record.employee_id.bank_account_ids:
                bank_id = self.env['res.partner.bank'].with_context(active_test=False).search([
                    ('acc_number', '=', bank.acc_number),
                ])
                if bank_id and bank_id.partner_id != partner_id:
                    raise UserError('La cuenta bancaria {0} del contacto {1} ya se encuentra registrada con el contacto {2}'.format(
                        bank.acc_number,
                        partner_id.name,
                        bank_id.partner_id.name,
                    ))
                if not bank_id:
                    partner_id.bank_ids.create({
                        'acc_number': bank.acc_number,
                        'bank_id': bank.bank_id.id,
                        'partner_id': partner_id.id,
                        'currency_id': bank.currency_id.id,
                        'moneda_bancaria': bank.currency_id.id,
                    })
            amount = record.total
            if amount and amount > 0:
                account_id, tipo_pago = self.get_payroll_account(record.employee_id.renta_sunat)
                bank_account_id = record.employee_id.bank_account_ids.filtered(
                    lambda o: o.hr_tipo_cuenta == 'AHORRO' and
                              o.hr_tipo_mov == 'SUELDO'
                )
                if len(bank_account_id) > 1:
                    raise UserError(
                        'Se encontró más de 1 cuenta tipo de Ahorros tipo Sueldo para el empleado {0}'.format(
                            record.employee_id.name))
                if not bank_account_id:
                    raise UserError('No se encontró una cuenta tipo de Ahorros tipo Sueldo para el empleado {0}'.format(
                        record.employee_id.name))
                partner_bank_id = partner_id.bank_ids.filtered(
                    lambda o: o.acc_number == bank_account_id.acc_number
                )
                if not partner_bank_id:
                    raise UserError('No se encontró una cuenta tipo de Ahorros tipo Sueldo para el contacto {0}'.format(
                        record.employee_id.name))
                journal_id = self.env['account.journal'].search([
                    ('bank_id', '=', partner_bank_id.bank_id.id),
                    ('currency_id.name', '=', 'PEN'),
                ])
                subtipo_pago = ''
                if self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_qui'):
                    subtipo_pago = '1Q'
                if self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_vac'):
                    subtipo_pago = 'VAC'
                if self.adelanto_id == self.env.ref('hr_payroll_community.tipo_adelanto_gra'):
                    subtipo_pago = 'GRA'
                data = {
                    'payment_type': 'outbound',
                    'partner_type': 'supplier',
                    'partner_id': partner_id.id,
                    'amount': amount if amount else 0.0,
                    'date': fields.Date.context_today(self),
                    'nota': record.name,
                    'tipo_pago': tipo_pago,
                    'partner_bank_id': partner_bank_id.id,
                    'subtipo_pago': subtipo_pago,
                }
                if journal_id:
                    data['journal_id'] = journal_id.id
                if account_id:
                    data['destination_account_id'] = account_id.id
                self.env['account.payment'].create(data)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Éxito',
                'message': 'Pagos generados correctamente.',
                'sticky': True,
            }
        }

    def get_payroll_account(self, renta_sunat):
        if renta_sunat == 'RENTA_4TA':
            tipo_pago = '2'
            account_id = self.env.company.cuenta_x_pagar_honorarios_soles
        else:
            tipo_pago = '3'
            account_id = self.env.company.cuenta_x_pagar_5ta_cat
        return account_id, tipo_pago

    def _cron_actualizar_grati(self):
        adelanto_grati_ids = self.env['salary.advance'].search([
            ('adelanto_id', '=', self.env.ref('hr_payroll_community.tipo_adelanto_gra').id),
        ])
        for adelanto_grati_id in adelanto_grati_ids:
            adelanto_grati_id.calcular_gratificacion()

    def resumen_banco(self):
        consolidado = {}
        for salary_advance_id in self:
            bank_account_id = salary_advance_id.employee_id.bank_account_ids.filtered(
                lambda o: o.hr_tipo_mov == 'SUELDO' and
                          o.hr_tipo_cuenta == 'AHORRO'
            )
            if len(bank_account_id) > 1:
                raise UserError('El empleado {0} tiene más de una cuenta de tipo SUELDO'.format(
                    salary_advance_id.employee_id.name
                ))

            banco = bank_account_id.bank_id.name.upper() if bank_account_id.bank_id.name else False
            if banco:
                if banco in consolidado:
                    consolidado[banco][salary_advance_id.id] = self.get_data_resumen_banco(salary_advance_id, bank_account_id)
                else:
                    consolidado[banco] = {
                        salary_advance_id.id: self.get_data_resumen_banco(salary_advance_id, bank_account_id)
                    }

        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 11,
            'bold': True,
            'underline': 1,
        })
        data_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 10,
            'border': 1,
        })
        total_bancos = {}
        for record in consolidado:
            subtotal_bancos = 0
            ws = wb.add_worksheet(record)
            ws.write(0, 0, 'ADELANTO DE QUINCENA - {0}'.format(record), titulo_style)
            ws.write(0, 3, '{0} - {1}'.format(MESES[self[0].date.month], self[0].date.year), titulo_style)
            ws.write(2, 0, 'N°', data_style)
            ws.write(2, 1, 'TIPO DOC.', data_style)
            ws.write(2, 2, 'NUM. DOC.', data_style)
            ws.write(2, 3, 'APELLIDO PAT.', data_style)
            ws.write(2, 4, 'APELLIDO MAT.', data_style)
            ws.write(2, 5, 'NOMBRES.', data_style)
            ws.write(2, 6, 'TIPO CUENTA', data_style)
            ws.write(2, 7, 'TIPO MOV.', data_style)
            ws.write(2, 8, 'MONEDA', data_style)
            ws.write(2, 9, 'NUM. CUENTA', data_style)
            ws.write(2, 10, 'IMPORTE', data_style)
            num = 0

            for num, empleado in enumerate(consolidado[record]):
                ws.write(3 + num, 0, num + 1, data_style)
                ws.write(3 + num, 1, consolidado[record][empleado]['tipo_doc'], data_style)
                ws.write(3 + num, 2, consolidado[record][empleado]['num_doc'], data_style)
                ws.write(3 + num, 3, consolidado[record][empleado]['apellido_pat'], data_style)
                ws.write(3 + num, 4, consolidado[record][empleado]['apellido_mat'], data_style)
                ws.write(3 + num, 5, consolidado[record][empleado]['nombres'], data_style)
                ws.write(3 + num, 6, consolidado[record][empleado]['tipo_cuenta'], data_style)
                ws.write(3 + num, 7, consolidado[record][empleado]['tipo_movimiento'], data_style)
                ws.write(3 + num, 8, consolidado[record][empleado]['tipo_moneda'], data_style)
                ws.write(3 + num, 9, consolidado[record][empleado]['num_cuenta'], data_style)
                ws.write(3 + num, 10, consolidado[record][empleado]['importe'], data_style)
                subtotal_bancos += consolidado[record][empleado]['importe']

            total_bancos[record] = subtotal_bancos
            ws.write(4 + num, 9, 'TOTAL', data_style)
            ws.write(4 + num, 10, total_bancos[record], data_style)
            ws.set_column('B:K', 15)

        total = 0
        num = 0
        ws = wb.add_worksheet('RESUMEN')
        ws.write(0, 0, 'ADELANTO DE QUINCENA', titulo_style)
        ws.write(0, 3, '{0} - {1}'.format(MESES[self[0].date.month], self[0].date.year), titulo_style)
        for num, record in enumerate(total_bancos):
            ws.write(2 + num, 2, record, titulo_style)
            ws.write(2 + num, 3, total_bancos[record], data_style)
            total += total_bancos[record]
        ws.write(3 + num, 2, 'TOTAL', titulo_style)
        ws.write(3 + num, 3, total, data_style)

        ws.set_column('C:D', 13)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Resumen_bancos'

            if temporal_id:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=archivo.temporal'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            temporal_id.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def get_data_resumen_banco(self, salary_advance_id, bank_account_id):
        importe = 0
        if salary_advance_id:
            importe = self.my_round(salary_advance_id.total, 2)
        return {
            'tipo_doc': salary_advance_id.employee_id.identification_type_id.name if salary_advance_id.employee_id.identification_type_id.name else '',
            'num_doc': salary_advance_id.employee_id.identification_id,
            'apellido_pat': salary_advance_id.employee_id.primer_apellido if salary_advance_id.employee_id.primer_apellido else salary_advance_id.employee_id.name,
            'apellido_mat': salary_advance_id.employee_id.segundo_apellido if salary_advance_id.employee_id.segundo_apellido else '',
            'nombres': salary_advance_id.employee_id.nombres if salary_advance_id.employee_id.nombres else '',
            'tipo_cuenta': bank_account_id.hr_tipo_cuenta,
            'tipo_movimiento': bank_account_id.hr_tipo_mov,
            'tipo_moneda': bank_account_id.currency_id.name,
            'num_cuenta': bank_account_id.acc_number,
            'importe': importe,
        }