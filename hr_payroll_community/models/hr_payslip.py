# -*- coding:utf-8 -*-

import babel
import io
import base64
import calendar
import xlsxwriter
import dateutil.parser
import math
import logging
from calendar import monthrange

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from dateutil.relativedelta import relativedelta
from pytz import utc
from num2words import num2words

from odoo import api, fields, models, tools, _
from odoo.addons import decimal_precision as dp
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_utils


ROUNDING_FACTOR = 16

MESES = {
    1: 'ENERO',
    2: 'FEBRERO',
    3: 'MARZO',
    4: 'ABRIL',
    5: 'MAYO',
    6: 'JUNIO',
    7: 'JULIO',
    8: 'AGOSTO',
    9: 'SEPTIEMBRE',
    10: 'OCTUBRE',
    11: 'NOVIEMBRE',
    12: 'DICIEMBRE',
}

_logger = logging.getLogger(__name__)


class HrPayslip(models.Model):
    _name = 'hr.payslip'
    _description = 'Pay Slip'

    @api.depends('date_from')
    def _compute_mes_numero(self):
        for payslip in self:
            payslip.mes_numero = payslip.date_to.month

    def get_costo_hora(self, sueldo_nominal, asignacion_familiar):
        return (sueldo_nominal + asignacion_familiar) / 240

    def get_factor(self, costo_hora, factor):
        return costo_hora * factor

    @api.depends('employee_id', 'date_from', 'date_to')
    def _get_inputs(self):
        for record in self:
            if record.date_from <= record.date_to:
                tz_offset = int(record.env.user.tz_offset.replace('-', '').replace('0', ''))
                date_from = datetime.combine(record.date_from, time(tz_offset, 0, 0))
                date_to = datetime.combine(record.date_to, time(tz_offset, 0, 0)) + timedelta(days=1)
                if record.planilla_cese:
                    inicio_planilla = int(self.env['ir.config_parameter'].sudo().get_param('inicio_planilla'))
                    fch_ini = record.date_from.replace(day=inicio_planilla) - relativedelta(months=1)
                    date_from = datetime.combine(fch_ini, time(tz_offset, 0, 0))
                overtime_id = record.env['hr.overtime'].search([
                    ('employee_id', '=', record.employee_id.id),
                    ('contract_id', '=', record.contract_id.id),
                    ('state', '=', 'approved'),
                    ('date_from', '>=', date_from),
                    ('date_to', '<=', date_to)
                ])
                _tasa_25 = 0
                _tasa_35 = 0
                _tasa_100 = 0
                _bonificaciones_extras = 0
                _total_horas_extras = 0

                _hora_25 = 0
                _hora_35 = 0
                _hora_100 = 0

                asignacion_familiar = 0
                if self.env['ir.config_parameter'].sudo().get_param('incluir_af'):
                    asignacion_familiar_value = float(
                        self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=0.0))
                    asignacion_familiar = asignacion_familiar_value if record.employee_id.asignacion_familiar else 0
                costo_hora = self.get_costo_hora(record.sueldo_nominal, asignacion_familiar)
                factor_25 = self.get_factor(costo_hora, 1.25)
                factor_35 = self.get_factor(costo_hora, 1.35)
                factor_100 = self.get_factor(costo_hora, 2)

                horas_25 = record.my_round(sum(overtime_id.mapped('hrs_25')), 2)
                horas_35 = record.my_round(sum(overtime_id.mapped('hrs_35')), 2)
                horas_100 = record.my_round(sum(overtime_id.mapped('hrs_100')), 2)

                record.tasa_25 = record.my_round(factor_25 * horas_25, 2)
                record.tasa_35 = record.my_round(factor_35 * horas_35, 2)
                record.tasa_100 = record.my_round(factor_100 * horas_100, 2)

                record.hora_25 = horas_25
                record.hora_35 = horas_35
                record.hora_100 = horas_100

                record.bonificaciones_extras = sum(overtime_id.mapped('importe_bonifaciones'))
                record.total_horas_extras = record.tasa_25 + record.tasa_35

    struct_id = fields.Many2one('hr.payroll.structure', string='Structure',
                                readonly=True, states={'draft': [('readonly', False)]},
                                help='Defines the rules that have to be applied to this payslip, accordingly '
                                     'to the contract chosen. If you let empty the field contract, this field isn\'t '
                                     'mandatory anymore and thus the rules applied will be all the rules set on the '
                                     'structure of all contracts of the employee valid for the chosen period')
    name = fields.Char(string='Payslip Name', readonly=True,
                       states={'draft': [('readonly', False)]})
    number = fields.Char(string='Reference', readonly=True, copy=False, help="References",
                         states={'draft': [('readonly', False)]})
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, readonly=True, help="Employee",
                                  states={'draft': [('readonly', False)]})
    date_from = fields.Date(string='Date From', readonly=True, required=True, help="Start date",
                            default=lambda self: fields.Date.to_string(date.today().replace(day=1)),
                            states={'draft': [('readonly', False)]})
    date_to = fields.Date(string='Date To', readonly=True, required=True, help="End date",
                          default=lambda self: fields.Date.to_string(
                              (datetime.now() + relativedelta(months=+1, day=1, days=-1)).date()),
                          states={'draft': [('readonly', False)]})
    # this is chaos: 4 states are defined, 3 are used ('verify' isn't) and 5 exist ('confirm' seems to have existed)
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('complete', 'Completado'),
        ('verify', 'Revisado'),
        ('done', 'Cierre'),
        ('cancel', 'Cancelada'),
    ], string='Status', index=True, readonly=True, copy=False, default='draft',
        help="""* When the payslip is created the status is \'Draft\'
                \n* If the payslip is under verification, the status is \'Waiting\'.
                \n* If the payslip is confirmed then status is set to \'Done\'.
                \n* When user cancel payslip the status is \'Rejected\'.""")
    line_ids = fields.One2many('hr.payslip.line', 'slip_id', string='Payslip Lines', readonly=True,
                               states={'draft': [('readonly', False)]})
    company_id = fields.Many2one('res.company', string='Company', readonly=True, copy=False, help="Company",
                                 default=lambda self: self.env['res.company']._company_default_get(),
                                 states={'draft': [('readonly', False)]})
    worked_days_line_ids = fields.One2many('hr.payslip.worked_days', 'payslip_id',
                                           string='Payslip Worked Days', copy=True, readonly=True,
                                           help="Payslip worked days",
                                           states={'draft': [('readonly', False)]})
    input_line_ids = fields.One2many('hr.payslip.input', 'payslip_id', string='Payslip Inputs',
                                     readonly=True, states={'draft': [('readonly', False)]})
    paid = fields.Boolean(string='Made Payment Order ? ', readonly=True, copy=False,
                          states={'draft': [('readonly', False)]})
    note = fields.Text(string='Internal Note', readonly=True, states={'draft': [('readonly', False)]})
    contract_id = fields.Many2one('hr.contract', string='Contract', readonly=True, help="Contract",
                                  states={'draft': [('readonly', False)]})
    details_by_salary_rule_category = fields.One2many('hr.payslip.line',
                                                      compute='_compute_details_by_salary_rule_category',
                                                      string='Details by Salary Rule Category', help="Details from the salary rule category")
    credit_note = fields.Boolean(string='Credit Note', readonly=True,
                                 states={'draft': [('readonly', False)]},
                                 help="Indicates this payslip has a refund of another")
    payslip_run_id = fields.Many2one('hr.payslip.run', string='Payslip Batches', readonly=True,
                                     copy=False, states={'draft': [('readonly', False)]})
    payslip_count = fields.Integer(compute='_compute_payslip_count', string="Payslip Computation Details")
    paid_leave_days = fields.Float(
        compute='_compute_leave_days',
        store=True,
        string="Ausencias Pagadas",
    )
    unpaid_leave_days = fields.Float(
        compute='_compute_leave_days',
        store=True,
        string="Ausencias No Pagadas",
    )
    # attendance_days
    dias_trabajados = fields.Float(
        compute='_compute_leave_days',
        store=True,
        string='Días Trabajados',
    )
    dias_enteros_trabajados = fields.Float(
        compute='_compute_leave_days',
        store=True,
        string='Días Enteros Trabajados',
    )
    # attendance_hours
    attendance_hours = fields.Float(
        compute='_compute_attendance',
        store=True,
        string='Horas Trabajadas',
    )
    sueldo_nominal = fields.Float(
        compute='_compute_leave_days',
        store=True,
        string='Sueldo nominal',
    )
    sueldo_basico_planilla = fields.Float(
        compute='_compute_leave_days',
        store=True,
        string='Sueldo básico planilla',
    )
    historico_ids = fields.One2many(
        comodel_name='hr.payslip.historico',
        inverse_name='payslip_id',
        string='Histórico',
    )
    afp_ids = fields.One2many(
        comodel_name='hr.payslip.afp',
        inverse_name='payslip_id',
        string='AFP',
    )

    # OVERTIME
    currency_id = fields.Many2one(
        comodel_name="res.currency",
        related="company_id.currency_id",
        string="Moneda",
        readonly=True,
        store=True,
    )
    overtime_ids = fields.Many2many(
        comodel_name='hr.overtime',
        string='Horas Extras',
    )
    tasa_25 = fields.Float(
        string='Hrs.25%',
        compute='_get_inputs',
    )
    tasa_35 = fields.Float(
        string='Hrs.35%',
        compute='_get_inputs',
    )
    total_horas_extras = fields.Float(
        string='Total Hras Extras',
        compute='_get_inputs',
    )
    tasa_100 = fields.Float(
        string='Hrs.Extra 100%',
        compute='_get_inputs',
    )
    hora_25 = fields.Float(
        string='Hrs.Extra 25%',
        compute='_get_inputs',
    )
    hora_35 = fields.Float(
        string='Hrs.Extra 35%',
        compute='_get_inputs',
    )
    hora_100 = fields.Float(
        string='Hrs.Extra 100%',
        compute='_get_inputs',
    )
    bonificaciones_extras = fields.Float(
        string='Bono Extras',
        compute='_get_inputs',
    )
    mes_numero = fields.Integer(
        string='Número de Mes',
        compute='_compute_mes_numero',
        store=True,
    )
    periodo_pago = fields.Char('Periodo')
    prestamo = fields.Float(string='Prestamo')
    planilla_cese = fields.Boolean(string='Planilla cese')

    #sumas generales
    suma_meses_provcts = fields.Float(string='Suma de meses anteriores Prov. CTS')
    suma_meses_provgratif = fields.Float(string='Suma de meses anteriores Prov. Gratif.')

    def action_recibo_pago(self):
        return self.env.ref('hr_payroll_community.cese_report_action').report_action(self)

    def cese_fecha(self):
        # hoy = fields.Date.context_today(self)
        hoy = self.date_to
        return '{0} {1} de {2} del {3}'.format(
            self.company_id.partner_id.l10n_pe_district.name.title(),
            hoy.day,
            MESES[hoy.month].capitalize(),
            hoy.year,
        )

    def cese_neto(self):
        neto_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_rule_net'))
        if neto_id:
            return self.my_round(neto_id.total, 2)
        return 0.00

    def cese_lbs(self):
        lbs = self.calcular_lbs(self.employee_id, self.contract_id, self.date_to)
        if lbs:
            return self.my_round(lbs['liquidacion_total'], 2)
        return 0.00

    def _compute_details_by_salary_rule_category(self):
        for payslip in self:
            payslip.details_by_salary_rule_category = payslip.mapped('line_ids').filtered(lambda line: line.category_id)

    def _compute_payslip_count(self):
        for payslip in self:
            payslip.payslip_count = len(payslip.line_ids)

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        if any(self.filtered(lambda payslip: payslip.date_from > payslip.date_to)):
            raise ValidationError(_("Payslip 'Date From' must be earlier 'Date To'."))

    def action_payslip_draft(self):
        return self.write({'state': 'draft'})

    def action_payslip_done(self):
        # for line in self.input_line_ids:
        #     if line.loan_line_id:
        #         line.loan_line_id.paid = True
        #         line.loan_line_id.loan_id._compute_loan_amount()
        # self.compute_sheet()
        return self.write({'state': 'done'})

    def action_payslip_cancel(self):
        if self.filtered(lambda slip: slip.state == 'done'):
            raise UserError(_("Cannot cancel a payslip that is done."))
        return self.write({'state': 'cancel'})

    def refund_sheet(self):
        for payslip in self:
            copied_payslip = payslip.copy({'credit_note': True, 'name': _('Refund: ') + payslip.name})
            copied_payslip.compute_sheet()
            copied_payslip.action_payslip_done()
        formview_ref = self.env.ref('hr_payroll_community.view_hr_payslip_form', False)
        treeview_ref = self.env.ref('hr_payroll_community.view_hr_payslip_tree', False)
        return {
            'name': ("Refund Payslip"),
            'view_mode': 'tree, form',
            'view_id': False,
            'res_model': 'hr.payslip',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': "[('id', 'in', %s)]" % copied_payslip.ids,
            'views': [(treeview_ref and treeview_ref.id or False, 'tree'),
                      (formview_ref and formview_ref.id or False, 'form')],
            'context': {}
        }

    def check_done(self):
        return True

    def unlink(self):
        if any(self.filtered(lambda payslip: payslip.state not in ('draft', 'cancel'))):
            raise UserError(_('You cannot delete a payslip which is not draft or cancelled!'))
        return super(HrPayslip, self).unlink()

    # TODO move this function into hr_contract module, on hr.employee object
    @api.model
    def get_contract(self, employee, date_from, date_to):
        """
        @param employee: recordset of employee
        @param date_from: date field
        @param date_to: date field
        @return: returns the ids of all the contracts for the given employee that need to be considered for the given dates
        """
        # a contract is valid if it ends between the given dates
        clause_1 = ['&', ('date_end', '<=', date_to), ('date_end', '>=', date_from)]
        # OR if it starts between the given dates
        clause_2 = ['&', ('date_start', '<=', date_to), ('date_start', '>=', date_from)]
        # OR if it starts before the date_from and finish after the date_end (or never finish)
        clause_3 = ['&', ('date_start', '<=', date_from), '|', ('date_end', '=', False), ('date_end', '>=', date_to)]
        clause_final = [('employee_id', '=', employee.id), ('state', '=', 'open'), '|',
                        '|'] + clause_1 + clause_2 + clause_3
        return self.env['hr.contract'].search(clause_final).ids

    def compute_sheet(self):
        for payslip in self:
            # LOAN
            date_from = payslip.date_from
            date_to = payslip.date_to

            lon_obj_2 = payslip.env['hr.loan'].search([
                ('employee_id', '=', payslip.employee_id.id),
                ('state', '=', 'approve'),
                ('date', '>=', date_from),
                ('date', '<=', date_to)
            ])
            payslip.prestamo = sum(lon_obj_2.mapped('loan_amount'))

            ttyme = fields.Date.from_string(date_from)

            payslip.name = _('BOLETA DE PAGO %s DE %s') % (
                payslip.employee_id.name.upper(), fields.Date.to_string(ttyme).upper())
            payslip.periodo_pago = fields.Date.to_string(ttyme).upper()

            payslip.afp_ids.unlink()
            afp_lines = payslip.get_lineas_afp()
            payslip.write({'afp_ids': afp_lines})

            payslip.historico_ids.unlink()
            prev_lines = self._get_payslip_lines(payslip.contract_id.ids, payslip.id)
            historico_lines = payslip.get_lineas_historico(prev_lines)
            _logger.info(f"Escribiendo líneas históricas: {historico_lines}")
            payslip.sudo().write({'historico_ids': historico_lines})
            payslip.get_sumas_provisiones(historico_lines)

            number = payslip.number or self.env['ir.sequence'].next_by_code('salary.slip')
            # delete old payslip lines
            payslip.line_ids.unlink()
            # set the list of contract for which the rules have to be applied
            # if we don't give the contract, then the rules to apply should be for all current contracts of the employee
            contract_ids = payslip.contract_id.ids or \
                           self.get_contract(payslip.employee_id, payslip.date_from, payslip.date_to)
            lines = [(0, 0, line) for line in self._get_payslip_lines(contract_ids, payslip.id)]
            payslip.write({'line_ids': lines, 'number': number})
            if payslip.contract_id:
                last_cts = self.env['cts'].search([
                    ('contract_id', '=', payslip.contract_id.id)
                ], order='fch_deposito desc', limit=1)

                if last_cts:
                    print('se mete aqui')
                    cts_input = payslip.input_line_ids.filtered(lambda x: x.code == 'CTSDCTA')
                    cts_ded_input = payslip.input_line_ids.filtered(lambda x: x.code == 'CTSDCTAD')

                    if cts_input:
                        cts_input.amount = last_cts.importe_depositado
                    if cts_ded_input:
                        cts_ded_input.amount = last_cts.importe_depositado

                    if not cts_input and not cts_ded_input:
                        print('se mete aqui y aqui ')
                        payslip.input_line_ids = [
                            (0, 0, {
                                'name': 'CTS Ingreso',
                                'code': 'CTSDCTA',
                                'amount': last_cts.importe_depositado,
                                'contract_id': payslip.contract_id.id,
                            }),
                            (0, 0, {
                                'name': 'CTS Deducción',
                                'code': 'CTSDCTAD',
                                'amount': last_cts.importe_depositado,
                                'contract_id': payslip.contract_id.id,
                            })
                        ]
        return True

    def get_lineas_afp(self):
        resultado = []
        mes = '{0:02d}'.format(self.date_to.month)
        comision_prima_id = self.env['comision.prima.afp'].search([
            ('mes', '=', mes),
            ('ano.name', '=', str(self.date_to.year)),
        ])
        if not comision_prima_id:
            afp_ids = self.env['afp'].search([])
            for afp_id in afp_ids:
                resultado.append((0, 0, {
                    'code': afp_id.name,
                    'comision_flujo': 0.00,
                    'comision_saldo': 0.00,
                    'prima_seguro': 0.00,
                    'aporte_obligatorio': 0.00,
                    'remu_max_asegurable': 0.00,
                }))
        else:
            for line in comision_prima_id.line_ids:
                resultado.append((0, 0, {
                    'code': line.afp_id.name,
                    'comision_flujo': line.comision_flujo,
                    'comision_saldo': line.comision_saldo,
                    'prima_seguro': line.prima_seguro,
                    'aporte_obligatorio': line.aporte_obligatorio,
                    'remu_max_asegurable': line.remu_max_asegurable,
                }))
        return resultado

    def get_lineas_historico(self, prev_lines):
        resultado = {}
        resultado_final = []

        rule_ids = self.env['hr.salary.rule'].search([
            ('historico', '=', True)
        ])
        _logger.info(f"Reglas históricas encontradas: {[rule.code for rule in rule_ids]}")

        for rule_id in rule_ids:
            _logger.info(f"Procesando regla: {rule_id.code}")
            for x in range(5, 0, -1):
                historico_payslip_id = self.search([
                    ('date_from', '=', self.date_from - relativedelta(months=x)),
                    ('employee_id', '=', self.employee_id.id),
                ])
                if historico_payslip_id:
                    line_id = historico_payslip_id.line_ids.filtered(lambda x: x.salary_rule_id == rule_id)
                    if line_id:
                        line_id = line_id[0]
                        if rule_id.id in resultado:
                            resultado[rule_id.id]['data'].append(line_id.total)
                        else:
                            resultado[rule_id.id] = {
                                'name': rule_id.name,
                                'code': rule_id.code,
                                'data': [line_id.total],
                            }
                        _logger.debug(f"Mes -{x}: Regla {rule_id.code}, Total {line_id.total}")
                    else:
                        if rule_id.id in resultado:
                            resultado[rule_id.id]['data'].append(0.00)
                        else:
                            resultado[rule_id.id] = {
                                'name': rule_id.name,
                                'code': rule_id.code,
                                'data': [0.00],
                            }
                        _logger.debug(f"Mes -{x}: Regla {rule_id.code}, sin datos históricos")
                else:
                    if rule_id.id in resultado:
                        resultado[rule_id.id]['data'].append(0.00)
                    else:
                        resultado[rule_id.id] = {
                            'name': rule_id.name,
                            'code': rule_id.code,
                            'data': [0.00],
                        }
                    _logger.warning(f"No se encontró boleta histórica para Mes -{x}, regla: {rule_id.code}")

            mes_presente = next((item for item in prev_lines if item["salary_rule_id"] == rule_id.id), False)
            if mes_presente:
                quantity = mes_presente['quantity']
                amount = mes_presente['amount']
                rate = mes_presente['rate']
                total = quantity * amount * rate / 100
                resultado[rule_id.id]['data'].append(total)
                _logger.debug(f"Mes presente: {rule_id.code}, Total {total}")
            else:
                resultado[rule_id.id]['data'].append(0.00)
                _logger.warning(f"Mes presente: No hay datos para la regla {rule_id.code}")

            existio_historico = 0
            tot_historico = 0
            prom_historico = 0
            for element in resultado[rule_id.id]['data']:
                if element:
                    existio_historico += 1
                    tot_historico += element

            fecha_ajustada = self.date_to + relativedelta(days=34)
            diferencia = relativedelta(fecha_ajustada, self.employee_id.contract_id.first_contract_date)
            meses_trabajados = diferencia.years * 12 + diferencia.months
            _logger.info(f"Empleado {self.employee_id.name}: Meses trabajados {meses_trabajados}")

            if meses_trabajados < 6 and rule_id.code in ['HE001', 'BONOTOT']:
                if existio_historico > 0:
                    prom_historico = self.my_round((tot_historico / meses_trabajados),2)
                    _logger.info(
                        f"Regla {rule_id.code}: Promedio ajustado a {existio_historico} meses con datos: {prom_historico}")
                else:
                    prom_historico = 0
                    _logger.warning(f"Regla {rule_id.code}: No hay meses con datos para calcular promedio ajustado")
            else:
                if existio_historico >= 3:
                    prom_historico = self.my_round((tot_historico / 6),3)
                    _logger.info(f"Regla {rule_id.code}: Promedio estándar (6 meses): {prom_historico}")
                else:
                    _logger.warning(f"Regla {rule_id.code}: No hay suficientes datos para calcular promedio estándar")

            resultado[rule_id.id]['data'].append(tot_historico)
            resultado[rule_id.id]['data'].append(prom_historico)

        for record in resultado:
            _logger.info(
                f"Finalizando regla {record}: Total {resultado[record]['data'][6]}, Promedio {resultado[record]['data'][7]}")
            resultado_final.append((0, 0, {
                'name': resultado[record]['name'],
                'code': resultado[record]['code'],
                'mes5_anterior': resultado[record]['data'][0],
                'mes4_anterior': resultado[record]['data'][1],
                'mes3_anterior': resultado[record]['data'][2],
                'mes2_anterior': resultado[record]['data'][3],
                'mes1_anterior': resultado[record]['data'][4],
                'mes_presente': resultado[record]['data'][5],
                'total': resultado[record]['data'][6],
                'promedio': resultado[record]['data'][7],
                'salary_rule_id': record,
            }))

        return resultado_final

    def generar_pagos(self):
        runs = self.mapped('payslip_run_id')
        for run in runs:
            run.generar_pagos()

    def get_sumas_provisiones(self, lineas):
        _logger.info("== INICIANDO get_sumas_provisiones ==")
        _logger.info("Lineas recibidas: %s", lineas)

        suma_meses_provcts = 0.0
        suma_meses_provgratif = 0.0

        for idx, linea in enumerate(lineas):
            _logger.info("Procesando línea %s: %s", idx, linea)

            datos = linea[2] if len(linea) > 2 else {}
            codigo = datos.get('code', '')

            _logger.info("Código encontrado en línea %s: %s", idx, codigo)

            if codigo == 'PROVCTS':
                suma_meses_provcts = (
                        datos.get('mes5_anterior', 0.0) +
                        datos.get('mes4_anterior', 0.0) +
                        datos.get('mes3_anterior', 0.0) +
                        datos.get('mes2_anterior', 0.0) +
                        datos.get('mes1_anterior', 0.0)
                )
                _logger.info(
                    "Sumatoria PROVCTS calculada en línea %s: %s",
                    idx, suma_meses_provcts
                )

            elif codigo == 'PROVGRA':
                suma_meses_provgratif = (
                        datos.get('mes5_anterior', 0.0) +
                        datos.get('mes4_anterior', 0.0) +
                        datos.get('mes3_anterior', 0.0) +
                        datos.get('mes2_anterior', 0.0) +
                        datos.get('mes1_anterior', 0.0)
                )
                _logger.info(
                    "Sumatoria PROVGRA calculada en línea %s: %s",
                    idx, suma_meses_provgratif
                )

        _logger.info("=== RESULTADOS FINALES ===")
        _logger.info("suma_meses_provcts: %s", suma_meses_provcts)
        _logger.info("suma_meses_provgratif: %s", suma_meses_provgratif)

        self.suma_meses_provcts = suma_meses_provcts
        self.suma_meses_provgratif = suma_meses_provgratif

        _logger.info("=== FIN get_sumas_provisiones ===")


    @api.model
    def get_worked_day_lines(self, contracts, date_from, date_to):
        """
        @param contract: Browse record of contracts
        @return: returns a list of dict containing the input that should be applied for the given contract between date_from and date_to
        """
        res = []
        # fill only if the contract as a working schedule linked
        for contract in contracts.filtered(lambda contract: contract.resource_calendar_id):
            day_from = datetime.combine(fields.Date.from_string(date_from), time.min)
            day_to = datetime.combine(fields.Date.from_string(date_to), time.max)
            es_cese = self.env.context.get('es_cese', False)
            leaves = {}
            day_leave_intervals = contract.employee_id.list_leaves(
                day_from,
                day_to,
                calendar=contract.resource_calendar_id,
            )

            # agregar vacaciones en lo que falta del mes:
            ultimo_dia = calendar.monthrange(int(day_to.year), int(day_to.month))[1]
            inicio_planilla = int(self.env['ir.config_parameter'].sudo().get_param('inicio_planilla'))
            fin_planilla = int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla'))
            adicional_leave_ids = contract.employee_id.list_leaves(
                day_to.replace(day=fin_planilla + 1),
                day_to.replace(day=ultimo_dia),
            )
            for element in adicional_leave_ids:
                if element[2].holiday_id.holiday_status_id.code in ['VAC', 'DME', 'ANA', 'DNA']:
                    day_leave_intervals.append(element)

            # quitamos las vacaciones del mes anterior:
            ultimo_dia = calendar.monthrange(int(day_from.year), int(day_from.month))[1]
            mes_pasado_leave_ids = contract.employee_id.list_leaves(
                day_from,
                day_from.replace(day=ultimo_dia) + relativedelta(days=1),
            )
            for element in mes_pasado_leave_ids:
                if element[2].holiday_id.holiday_status_id.code in ['VAC', 'DME', 'ANA', 'DNA']:
                    if element in day_leave_intervals:
                        day_leave_intervals.remove(element)

            # solo si es boleta de cese agregamos las ausencias de los ultimos dias del mes pasado
            if es_cese and inicio_planilla != 1:
                fch_mes_anterior = day_from - relativedelta(months=1)
                ultimo_dia_mes_anterior = calendar.monthrange(int(fch_mes_anterior.year), int(fch_mes_anterior.month))[1]
                adicional_leave_ids = contract.employee_id.list_leaves(
                    (day_from - relativedelta(months=1)).replace(day=fin_planilla + 1),
                    (day_to - relativedelta(months=1)).replace(day=ultimo_dia_mes_anterior),
                )
                for element in adicional_leave_ids:
                    if element[2].holiday_id.holiday_status_id.code in ['FJU', 'FIN', 'PPE', 'PPH']:
                        day_leave_intervals.append(element)

            ausencia_ids = set()
            for leave_interval in day_leave_intervals:
                ausencia_ids.add(leave_interval[2])

            vacaciones_mes_completo = False
            ausencia_ids = list(ausencia_ids)
            ausencia_final_ids = []

            for element in ausencia_ids:
                if element.holiday_id.holiday_status_id.code != 'VACVTA':
                    ausencia_final_ids.append(element)

            for ausencia_id in ausencia_final_ids:
                holiday = ausencia_id.holiday_id
                tipos = holiday.holiday_status_id
                _logger.warning(
                    "🧪 DEBUG AUSENCIA | Empleado: %s | Holiday ID: %s | Tipo: %s | request_date_from: %s | date_from payslip: %s",
                    contract.employee_id.name,
                    holiday.id,
                    tipos.code if tipos else 'SIN TIPO',
                    holiday.request_date_from,
                    date_from
                )
                # 🔴 VALIDACION SEGURA + LOG DE ERROR
                if not holiday.request_date_from:
                    _logger.error(
                        "🚨 ERROR: Holiday sin request_date_from | Empleado: %s | Holiday ID: %s | Tipo: %s",
                        contract.employee_id.name,
                        holiday.id,
                        tipos.code if tipos else 'SIN TIPO',
                    )
                    continue

                if not es_cese and holiday.request_date_from < date_from:
                    continue

                for tipo in tipos:
                    holiday_filtrado = holiday.filtered(lambda x: x.holiday_status_id == tipo)

                    for hf in holiday_filtrado:
                        if hf.holiday_status_id in leaves:
                            leaves[hf.holiday_status_id]['number_of_days'] += hf.number_of_days
                            leaves[hf.holiday_status_id]['number_of_hours'] += hf.number_of_hours_display
                        else:
                            if hf.number_of_days == 30:
                                if date_to.month == hf.date_to.month:
                                    leaves.setdefault(hf.holiday_status_id, {
                                        'name': hf.holiday_status_id.name or _('Global Leaves'),
                                        'sequence': 5,
                                        'code': hf.holiday_status_id.code or 'GLOBAL',
                                        'number_of_days': hf.number_of_days,
                                        'number_of_hours': hf.number_of_hours_display,
                                        'contract_id': contract.id,
                                    })
                                    vacaciones_mes_completo = True
                            else:
                                fch_inicio_vac = (hf.date_from - relativedelta(hours=5)).date()
                                fch_fin_vac = (hf.date_to - relativedelta(hours=5)).date()
                                if es_cese or not (fch_inicio_vac < date_from and fch_fin_vac < date_to):
                                    leaves.setdefault(hf.holiday_status_id, {
                                        'name': hf.holiday_status_id.name or _('Global Leaves'),
                                        'sequence': 5,
                                        'code': hf.holiday_status_id.code or 'GLOBAL',
                                        'number_of_days': hf.number_of_days,
                                        'number_of_hours': hf.number_of_hours_display,
                                        'contract_id': contract.id,
                                    })

            if not vacaciones_mes_completo:
                work_data = contract.employee_id.get_work_days_data(day_from, day_to,
                                                                    calendar=contract.resource_calendar_id)
                attendances = {
                    'name': _("Normal Working Days paid at 100%"),
                    'sequence': 1,
                    'code': 'WORK100',
                    'number_of_days': work_data['days'],
                    'number_of_hours': work_data['hours'],
                    'contract_id': contract.id,
                }

                res.append(attendances)
            res.extend(leaves.values())
        return res

    def get_advac(self, adv_obj):
        return adv_obj.total

    @api.model
    def get_inputs(self, contracts, date_from, date_to):

        res = []

        structure_ids = contracts.get_all_structures()
        rule_ids = self.env['hr.payroll.structure'].browse(structure_ids).get_all_rules()
        sorted_rule_ids = [id for id, sequence in sorted(rule_ids, key=lambda x: x[1])]
        inputs = self.env['hr.salary.rule'].browse(sorted_rule_ids).mapped('input_ids')

        for contract in contracts:
            for input in inputs:
                input_data = {
                    'name': input.name,
                    'code': input.code,
                    'contract_id': contract.id,
                }
                res += [input_data]

        # LOAN
        contract_obj = self.env['hr.contract']
        emp_id = contract_obj.browse(contracts[0].id).employee_id
        lon_obj = self.env['hr.loan'].search([
            ('employee_id', '=', emp_id.id),
            ('state', '=', 'approve')
        ])

        for loan in lon_obj:
            for loan_line in loan.loan_lines:
                if date_from <= loan_line.date <= date_to and not loan_line.paid:
                    for result in res:
                        if result.get('code') == 'LO':
                            if 'amount' in result:
                                result['amount'] += loan_line.amount
                            else:
                                result['amount'] = loan_line.amount
                            result['loan_line_id'] = loan_line.id

        ##############
        ## ADELANTO ##
        ##############
        contract_obj = self.env['hr.contract']
        emp_id = contract_obj.browse(contracts[0].id).employee_id
        adv_salary = self.env['salary.advance'].search([
            ('employee_id', '=', emp_id.id),
            ('state', '=', 'approve'),
            ('date', '>=', date_from),
            ('date', '<=', date_to),
        ])
        # agregamos vacaciones de los dias que quedan del mes
        ultimo_dia_mes = calendar.monthrange(date_to.year, date_to.month)[1]
        ultima_fecha = '{0}-{1}-{2}'.format(
            date_to.year,
            date_to.month,
            ultimo_dia_mes
        )
        adv_salary |= self.env['salary.advance'].search([
           ('employee_id', '=', emp_id.id),
           ('state', '=', 'approve'),
           ('date', '>=', date_to),
           ('date', '<=', dateutil.parser.parse(ultima_fecha).date()),
           ('adelanto_id.code', '=', 'ADVAC'),
        ])

        # TODO: EVALUAR 2 CASUISTICAS:
        #  - SALE DE VACACIONES EL 1 DE ABRIL PERO SU ADELANTO ES CON FECHA DEL 31 MARZO
        #  - SALE DE VACACIONES EL 25 DE MARZO POR 2 DIAS Y SU ADELANTO ES EL 24
        ultimo_dia_mes = calendar.monthrange(date_from.year, date_from.month)[1]
        ultima_fecha = '{0}-{1}-{2}'.format(
            date_from.year,
            date_from.month,
            ultimo_dia_mes
        )
        adv_salary -= self.env['salary.advance'].search([
            ('employee_id', '=', emp_id.id),
            ('state', '=', 'approve'),
            ('date', '>=', date_from),
            ('date', '<', dateutil.parser.parse(ultima_fecha).date()),
            ('adelanto_id.code', '=', 'ADVAC'),
        ])

        for adv_obj in adv_salary:
            amount = adv_obj.total
            code = adv_obj.adelanto_id.code

            # Regresa el index del item que hace match
            index = next((i for i, item in enumerate(res) if item["code"] == code), False)
            if type(index) == int:
                if 'amount' in res[index]:
                    res[index]['amount'] += amount if code != 'ADVAC' else self.get_advac(adv_obj)
                else:
                    res[index]['amount'] = amount if code != 'ADVAC' else self.get_advac(adv_obj)

                if code == 'ADVAC':
                    index_vac = next((i for i, item in enumerate(res) if item["code"] == 'VAC'), False)
                    if type(index_vac) == int:
                        if 'amount' in res[index_vac]:
                            res[index_vac]['amount'] += adv_obj.rem_vacacional
                        else:
                            res[index_vac]['amount'] = adv_obj.rem_vacacional
                    elif not index_vac:
                        input_data = {
                            'code': 'VAC',
                            'contract_id': contracts[0].id,
                            'name': 'Remuneración Vacacional',
                            'amount': adv_obj.rem_vacacional,
                        }
                        res += [input_data]
            else:
                input_data = {
                    'code': code,
                    'contract_id': contracts[0].id,
                    'name': adv_obj.adelanto_id.name,
                    'amount': amount if code != 'ADVAC' else self.get_advac(adv_obj),
                }
                res += [input_data]
                if code == 'ADVAC':
                    input_data = {
                        'code': 'VAC',
                        'contract_id': contracts[0].id,
                        'name': 'Remuneración Vacacional',
                        'amount': adv_obj.rem_vacacional,
                    }
                    res += [input_data]

        # DESCANSOS Y FERIADOS TRABAJADOS
        dft_ids = self.env['descanso.feriado.trabajado'].search([
            ('employee_id', '=', emp_id.id),
            ('state', '=', 'done'),
            ('date_id.fecha', '>=', date_from),
            ('date_id.fecha', '<=', date_to),
        ])
        input_data = {
            'code': self.env.ref('hr_payroll_community.descanso_feriado_trabajado_sequence').prefix,
            'contract_id': contracts[0].id,
            'name': 'Descansos y feriados trabajados',
            'amount': sum(dft_ids.mapped('total')),
        }
        res += [input_data]

        ###################
        # DESCANSO MEDICO #
        ###################
        # El tema del subsidio funciona asi:
        # Si el trabajador tiene 20 dias de descanso medico acumulados en el año, se le paga el subsidio (el estado paga)
        # Si el año anterior, en diciembre, se le pago subsidio, se le seguira pagando el subsidio hasta que regrese a trabajar
        # Los descansos medicos son dentro del mes calendario, por lo tanto se realizara la busqueda desde el primer dia del mes
        # hasta el ultimo dia del mes. El cambio sera:
        # Lo que dice date_from se cambiara por date_to.replace(day=1)
        # Lo que dice date_to se cambiara por date_to.replace(day=ultimo_dia_mes)

        ultimo_dia_mes = calendar.monthrange(date_to.year, date_to.month)[1]
        total_pre = 0
        total_periodo = 0
        leave_ids = self.env['hr.leave'].search([
            ('employee_id', '=', emp_id.id),
            ('state', '=', 'validate'),
            ('request_date_from', '>=', '{0}-01-01'.format(date_to.year)),
            ('request_date_to', '<', date_to.replace(day=1)),
            ('holiday_status_id.code', '=', 'DME'),
        ])
        if leave_ids:
            total_pre += sum(leave_ids.mapped('number_of_days'))

        leave_ids = self.env['hr.leave'].search([
            '&', '&', '&',
            ('holiday_status_id.code', '=', 'DME'),
            ('employee_id', '=', emp_id.id),
            ('state', '=', 'validate'),
            # '|', '|',
            '|',
            '&', '&',
            # Empieza durante el periodo de la planilla y termina en el siguiente periodo
            ('request_date_from', '>=', date_to.replace(day=1)),
            ('request_date_from', '<=', date_to.replace(day=ultimo_dia_mes)),
            ('request_date_to', '>=', date_to.replace(day=ultimo_dia_mes)),
            # '&', '&',
            # Empieza en el periodo anterior y termina durante el periodo de la planilla
            # ('request_date_from', '<=', date_from),
            # ('request_date_to', '>=', date_from),
            # ('request_date_to', '<=', date_to),
            '&', '&', '&',
            # Empieza y termina durante el periodo de la planilla
            ('request_date_from', '>=', date_to.replace(day=1)),
            ('request_date_from', '<=', date_to.replace(day=ultimo_dia_mes)),
            ('request_date_to', '>=', date_to.replace(day=1)),
            ('request_date_to', '<=', date_to.replace(day=ultimo_dia_mes)),
            # '&',
            # Empieza antes del periodo de la planilla y termina despues del periodo de la planilla
            # ('request_date_from', '<=', date_from),
            # ('request_date_to', '>=', date_to),
        ])

        # Vamos a evaluar el caso de que venga con subsidio continuo
        subsidio_continuo = False
        ano_pasado = date_to.year - 1
        fin_planilla = int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla'))
        # fch_fin_planilla = '{0}-12-{1}'.format(ano_pasado, fin_planilla)
        fch_fin_planilla = '{0}-12-31'.format(ano_pasado)
        payslip_ano_pasado_id = self.env['hr.payslip'].search([
            ('employee_id', '=', emp_id.id),
            # ('state', '=', 'validate'),
            ('date_to', '=', fch_fin_planilla),
        ])
        mes_dmed = 0
        if leave_ids:
            if payslip_ano_pasado_id:
                payslip_line_id = payslip_ano_pasado_id.line_ids.filtered(
                    lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_SDME')
                )
                if payslip_line_id and payslip_line_id.total > 0:
                    descanso_medico_ano_pasado = self.env['hr.leave'].search([
                        ('employee_id', '=', emp_id.id),
                        ('state', '=', 'validate'),
                        ('request_date_to', '=', '{0}-12-31'.format(ano_pasado)),
                        ('holiday_status_id.code', '=', 'DME'),
                    ])
                    if descanso_medico_ano_pasado:
                        for mes_dmed in range(1, date_to.month + 1):
                            descanso_medico_inicio_mes_id = self.env['hr.leave'].search([
                                ('employee_id', '=', emp_id.id),
                                ('state', '=', 'validate'),
                                ('request_date_to', '=', '{0}-{1:02d}-01'.format(date_to.year, mes_dmed)),
                                ('holiday_status_id.code', '=', 'DME'),
                            ])
                            if descanso_medico_inicio_mes_id:
                                descanso_medico_fin_mes_id = self.env['hr.leave'].search([
                                    ('employee_id', '=', emp_id.id),
                                    ('state', '=', 'validate'),
                                    ('request_date_to', '=', '{0}-{1:02d}-01'.format(date_to.year, mes_dmed)),
                                    ('holiday_status_id.code', '=', 'DME'),
                                ])
                                if not descanso_medico_fin_mes_id:
                                    break
            if mes_dmed == date_to.month:
                subsidio_continuo = True

            total_periodo += sum(leave_ids.mapped('number_of_days'))
            if subsidio_continuo:
                res += [{
                    'code': 'SDMED',
                    'contract_id': contracts[0].id,
                    'name': 'SUBSIDIO DMEDICO (DIAS)',
                    'amount': total_periodo,
                }]
                res += [{
                    'code': 'SDME',
                    'contract_id': contracts[0].id,
                    'name': 'Subsidio DMedico',
                    # 'amount': total_periodo * emp_id.contract_id.wage / 30,
                    'amount': emp_id.subsidio_medico / 30 * total_periodo,
                }]
            else:
                if total_pre >= 20:
                    res += [{
                        'code': 'SDMED',
                        'contract_id': contracts[0].id,
                        'name': 'SUBSIDIO DMEDICO (DIAS)',
                        'amount': total_periodo,
                    }]
                    res += [{
                        'code': 'SDME',
                        'contract_id': contracts[0].id,
                        'name': 'Subsidio DMedico',
                        # 'amount': total_periodo * emp_id.contract_id.wage / 30,
                        'amount': emp_id.subsidio_medico / 30 * total_periodo,
                    }]
                else:
                    if total_periodo + total_pre >= 20:
                        res += [{
                            'code': 'DMED',
                            'contract_id': contracts[0].id,
                            'name': 'DESCANSO MEDICO (DIAS)',
                            'amount': 20 - total_pre,
                        }]
                        res += [{
                            'code': 'DME',
                            'contract_id': contracts[0].id,
                            'name': 'Descanso Medico',
                            'amount': (20 - total_pre) * emp_id.contract_id.wage / 30,
                        }]
                        res += [{
                            'code': 'SDMED',
                            'contract_id': contracts[0].id,
                            'name': 'SUBSIDIO DMEDICO (DIAS)',
                            'amount': total_periodo - (20 - total_pre),
                        }]
                        res += [{
                            'code': 'SDME',
                            'contract_id': contracts[0].id,
                            'name': 'Subsidio DMedico',
                            # 'amount': (total_periodo - (20 - total_pre)) * emp_id.contract_id.wage / 30,
                            'amount': emp_id.subsidio_medico / 30 * (total_periodo - (20 - total_pre)),
                        }]
                    else:
                        res += [{
                            'code': 'DMED',
                            'contract_id': contracts[0].id,
                            'name': 'DESCANSO MEDICO (DIAS)',
                            'amount': total_periodo,
                        }]
                        res += [{
                            'code': 'DME',
                            'contract_id': contracts[0].id,
                            'name': 'Descanso Medico',
                            'amount': total_periodo * emp_id.contract_id.wage / 30,
                        }]

        # GRATIFICACION
        if date_to.month == 7 or date_to.month == 12:
            salary_advance_id = self.env['salary.advance'].search([
                ('employee_id', '=', emp_id.id),
                ('date', '=', date_to.replace(day=15)),
                ('adelanto_id', '=', self.env.ref('hr_payroll_community.tipo_adelanto_gra').id)
            ])
            if salary_advance_id:
                res += [{
                    'code': 'NBI',
                    'contract_id': contracts[0].id,
                    'name': 'Gratificacion: Base imponible',
                    'amount': salary_advance_id.nueva_base_imp,
                }]
                res += [{
                    'code': 'BONGRAT',
                    'contract_id': contracts[0].id,
                    'name': 'Gratificacion: Bonif. Extraord.',
                    'amount': salary_advance_id.bonif_ext,
                }]
            else:
                res += [{
                    'code': 'NBI',
                    'contract_id': contracts[0].id,
                    'name': 'Gratificacion: Base imponible',
                    'amount': 0,
                }]
                res += [{
                    'code': 'BONGRAT',
                    'contract_id': contracts[0].id,
                    'name': 'Gratificacion: Bonif. Extraord.',
                    'amount': 0,
                }]

        # OTRA ENTRADA EXCEL MASIVO
        otra_entrada_ids = self.env['otra.entrada'].search([
            ('employee_id', '=', emp_id.id),
            ('fch_inicio', '=', date_from),
            ('fch_fin', '=', date_to),
        ])
        for otra_entrada_id in otra_entrada_ids:
            res += [{
                'code': otra_entrada_id.code,
                'contract_id': contracts[0].id,
                'name': otra_entrada_id.name,
                'amount': otra_entrada_id.amount,
            }]

        if self.env.context.get('es_cese', False):
            lbs_data = self.calcular_lbs(emp_id, contracts[0], self.env.context['fch_cese'])
            res += [{
                'code': 'CTS_LBS',
                'contract_id': contracts[0].id,
                'name': 'CTS LBS',
                'amount': 0 if emp_id.categoria_kmc == 'practicante' else lbs_data['cts_por_abonar_total_monto'],
            }]
            res += [{
                'code': 'GRAT_LBS',
                'contract_id': contracts[0].id,
                'name': 'GRAT LBS',
                'amount': 0 if emp_id.categoria_kmc == 'practicante' else lbs_data['gratificacion_por_abonar_total_monto'],
            }]
            res += [{
                'code': 'VAC_LBS',
                'contract_id': contracts[0].id,
                'name': 'VAC LBS',
                'amount': 0 if emp_id.categoria_kmc == 'practicante' else lbs_data['vacaciones_por_abonar_subtotal_monto'],
            }]

        # Feriados y domingos
        if self.env.context.get('es_cese', False):
            if self.env.context.get('fch_cese', False):
                ultimo_dia_mes = self.env.context.get('fch_cese').day
        else:
            ultimo_dia_mes = calendar.monthrange(date_to.year, date_to.month)[1]
        feriado_ids = self.env['feriado'].search([
            ('fecha', '>=', date_to.replace(day=1)),
            ('fecha', '<=', date_to.replace(day=ultimo_dia_mes)),
        ])
        feriados = feriado_ids.filtered(
            lambda o: o.tipo == 'feriado'
        )
        res += [{
            'code': 'DIAS_FER',
            'contract_id': contracts[0].id,
            'name': 'Feriados',
            'amount': len(feriados),
        }]
        descansos = feriado_ids.filtered(
            lambda o: o.tipo == 'descanso'
        )

        DIAS_DESS = 0
        DIAS_DESD = 0

        for descanso in descansos:
            dia_semana_num = descanso.fecha.weekday()
            if dia_semana_num == 5:
                DIAS_DESS += 1
            if dia_semana_num == 6:
                DIAS_DESD += 1

        res += [{
            'code': 'DIAS_DESS',
            'contract_id': contracts[0].id,
            'name': 'Descansos Sábados',
            'amount': DIAS_DESS,
        }]

        res += [{
            'code': 'DIAS_DESD',
            'contract_id': contracts[0].id,
            'name': 'Descansos Domingos',
            'amount': DIAS_DESD,
        }]

        last_day = calendar.monthrange(date_to.year, date_to.month)[1]
        end_of_month = date(date_to.year, date_to.month, last_day)

        # Utilidad
        cuadro_utilidad_id = self.env['utilidad.cuadro'].search([
            ('fch_emision', '>=', date_from),
            ('fch_emision', '<=', end_of_month),
        ], order='id desc', limit=1)
        if cuadro_utilidad_id:
            utilidad_id = self.env['utilidad'].search([
                ('employee_id', '=', emp_id.id),
                ('ano_id', '=', cuadro_utilidad_id.ano_id.id),
            ])

            res += [{
                'code': 'UTILIDAD',
                'contract_id': contracts[0].id,
                'name': 'Utilidades',
                'amount': utilidad_id.neto_pagar,
            }]
        else:
            res += [{
                'code': 'UTILIDAD',
                'contract_id': contracts[0].id,
                'name': 'Utilidades',
                'amount': 0,
            }]

        # ==========================
        # Agregar entradas de CTS
        # ==========================
        for contract in contracts:
            cts = self.env['cts'].search([
                ('contract_id', '=', contract.id)
            ], order='fch_deposito desc', limit=1)

            if cts:
                res += [
                    {
                        'name': 'CTS Ingreso',
                        'code': 'CTSDCTA',
                        'amount': cts.importe_depositado,
                        'contract_id': contract.id,
                        'cts_id': cts.id,
                    },
                    {
                        'name': 'CTS Deducción',
                        'code': 'CTSDCTAD',
                        'amount': cts.importe_depositado,
                        'contract_id': contract.id,
                        'cts_id': cts.id,
                    }
                ]

        return res

    def get_bono_prom(self, planilla_id):
        return self.my_round(sum(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'bono').mapped('promedio')), 2)

    def get_bono_prom_menor_6_meses(self, planilla_id, ctd_planillas):
        return self.my_round(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'bono').total / ctd_planillas, 2)

    def calcular_lbs(self, emp_id, contract_id, fch_cese):
        _logger.info("Iniciando cálculo de liquidación para el empleado %s", emp_id.name)
        _logger.info("Iniciando cálculo de liquidación para el empleado %s", emp_id.name)
        _logger.info("Fecha de ingreso: %s", contract_id.first_contract_date)
        _logger.info("Fecha de cese (fch_fin): %s", fch_cese)

        try:
            # Obtener el último contrato del empleado
            ultimo_contrato = self.env['hr.contract'].search(
                [('employee_id', '=', emp_id.id)], order='date_start desc', limit=1
            )

            if not ultimo_contrato:
                raise ValueError(f"No se encontró ningún contrato para el empleado {emp_id.name}")

            is_practicante = (
                    emp_id.categoria_kmc == 'practicante')

            _logger.info(
                "Empleado %s | categoria_kmc=%s | practicante=%s",
                emp_id.name,
                emp_id.categoria_kmc,
                is_practicante
            )

            # 🚨 SI ES PRACTICANTE → NO CALCULAR NADA
            if is_practicante:
                _logger.warning("⚠️ Empleado practicante → sadcálculo LBS omitido")

                return {
                    'sueldo_basico': 0,
                    'asignacion_familiar': 0,
                    'hora_extra_prom': 0,
                    'bono_prom': 0,
                    'sub_total': 0,
                    'grat_prom': 0,
                    'total': 0,
                    'cts_total': 0,
                    'gratificacion_total': 0,
                    'vacaciones_total': 0,
                    'liquidacion_total': 0,
                }

            fch_ingreso = ultimo_contrato.first_contract_date
            fch_cese = ultimo_contrato.date_end
            _logger.info("Último contrato encontrado: %s con fecha de ingreso %s", ultimo_contrato.name, fch_ingreso)

            # 🔴 VALIDACIÓN: SI TRABAJÓ ≤ 29 DÍAS → LBS = 0
            dias_trabajados = (fch_cese - fch_ingreso).days + 1

            _logger.warning("🧪 VALIDACIÓN DÍAS LBS → Ingreso: %s | Cese: %s | Días trabajados: %s",
                            fch_ingreso, fch_cese, dias_trabajados)

            if dias_trabajados <= 29:
                _logger.warning("⛔ LBS = 0 → empleado trabajó %s días (<=29)", dias_trabajados)

                return {
                    'cts_por_abonar_total_monto': 0,
                    'gratificacion_por_abonar_total_monto': 0,
                    'vacaciones_por_abonar_subtotal_monto': 0,
                    'vacaciones_por_abonar_total_monto': 0,
                    'liquidacion_total': 0,
                }


            sueldo_basico = self.lbs_get_sueldo_basico(contract_id)
            asignacion_familiar = self.lbs_get_asignacion_familiar(emp_id)
            hora_extra_prom, bono_prom = self.lbs_get_prom(emp_id)
            sub_total = self.lbs_get_sub_total(sueldo_basico, asignacion_familiar, hora_extra_prom, bono_prom)
            _logger.info("Subtotal calculado: %s", sub_total)

            # Gratificación
            grat_prom = self.lbs_get_grat_prom(emp_id, sub_total, sueldo_basico)
            total = self.lbs_get_total(sub_total, grat_prom)
            _logger.info("Total calculado: %s", total)

            # CTS
            fch_por_abonar, cts_abonada, cts_por_abonar = self.lbs_cts(fch_ingreso, fch_cese)
            dif = relativedelta(fch_cese + relativedelta(days=1), fch_por_abonar)
            _logger.info("Diferencia para CTS: Meses=%d, Días=%d", dif.months, dif.days)

            cts_por_abonar_meses_monto = self.lbs_cts_meses_monto(total, dif.months)
            cts_por_abonar_dias_monto = self.lbs_cts_dias_monto(total, dif.days)
            _logger.info("CTS por abonar: Meses=%s, Días=%s", cts_por_abonar_meses_monto, cts_por_abonar_dias_monto)

            cts_descuento_dias, cts_descuento_dias_texto, cts_descuento_formula = self.lbs_cts_descuento_texto(total,
                                                                                                               emp_id,
                                                                                                               fch_cese)
            _logger.info("CTS descuento días: %d, Texto: %s, Fórmula: %s", cts_descuento_dias, cts_descuento_dias_texto,
                         cts_descuento_formula)

            cts_descuento_monto = self.lbs_cts_descuento_monto(total, cts_descuento_dias)
            cts_por_abonar_total_monto = self.lbs_cts_total(cts_por_abonar_meses_monto, cts_por_abonar_dias_monto,
                                                            cts_descuento_monto)
            _logger.info("CTS total por abonar: %s", cts_por_abonar_total_monto)

            # Gratificación
            fch_por_abonar, gratificacion_por_abonar = self.lbs_grat_truca(fch_cese,fch_ingreso, emp_id)
            dif = relativedelta(fch_cese + relativedelta(days=1), fch_por_abonar)
            _logger.info("Diferencia para gratificación: Meses=%d, Días=%d", dif.months, dif.days)

            gratificacion_por_abonar_meses_monto = self.lbs_grat_truca_meses_monto(sub_total, dif.months)
            gratificacion_por_abonar_dias_monto = self.lbs_grat_truca_dias_monto(sub_total, dif.days)
            _logger.info("Gratificación por abonar: Meses=%s, Días=%s", gratificacion_por_abonar_meses_monto,
                         gratificacion_por_abonar_dias_monto)

            gratificacion_descuento_dias, gratificacion_descuento_dias_texto, gratificacion_descuento_formula = self.lbs_grat_truca_descuento_texto(
                sub_total, emp_id, fch_cese)
            _logger.info("Gratificación descuento días: %d, Texto: %s, Fórmula: %s", gratificacion_descuento_dias,
                         gratificacion_descuento_dias_texto, gratificacion_descuento_formula)

            gratificacion_descuento_monto = self.lbs_grat_truca_descuento_monto(sub_total, gratificacion_descuento_dias)
            gratificacion_por_abonar_subtotal_monto = self.lbs_grat_truca_subtotal(gratificacion_por_abonar_meses_monto,
                                                                                   gratificacion_por_abonar_dias_monto,
                                                                                   gratificacion_descuento_monto)
            gratificacion_por_abonar_bonificacion = self.lbs_grat_truca_bonificacion(emp_id,
                                                                                     gratificacion_por_abonar_subtotal_monto)
            gratificacion_por_abonar_total_monto = self.lbs_grat_truca_total(gratificacion_por_abonar_subtotal_monto,
                                                                             gratificacion_por_abonar_bonificacion)
            _logger.info("Gratificación total por abonar: %s", gratificacion_por_abonar_total_monto)

            # # Vacaciones
            # fch_por_abonar, vacaciones_por_abonar = self.lbs_vac_trunca(fch_ingreso, fch_cese)
            # dif = relativedelta(fch_cese + relativedelta(days=0), fch_por_abonar)
            # # Ajustar días truncos si el mes tiene 31 días
            # if dias_en_mes_ingreso == 31 and dias_trabajados_mes_ingreso <= 10:
            #     dif_dias = dif.days + 1
            #     _logger.info("Días ajustados para vacaciones truncas: %s", dif_dias)
            # else:
            #     dif_dias = dif.days
            # _logger.info("Diferencia para vacaciones: Años=%d, Meses=%d, Días=%d", dif.years, dif.months, dif.days)

            # ** Vacaciones **
            _logger.info("Calculando vacaciones truncas...")
            fch_por_abonar, vacaciones_por_abonar = self.lbs_vac_trunca(fch_ingreso, fch_cese)
            _logger.info("Fecha por abonar para vacaciones truncas: %s", fch_por_abonar)
            _logger.info("Rango de vacaciones por abonar: %s", vacaciones_por_abonar)

            dif = relativedelta(fch_cese + relativedelta(days=0), fch_por_abonar)
            _logger.info("Diferencia para vacaciones truncas: Años=%d, Meses=%d, Días=%d", dif.years, dif.months,
                         dif.days)

            # Validar días según lógica de tiempo de servicio
            dias_en_mes_ingreso = (fch_ingreso + relativedelta(day=31)).day
            dias_trabajados_mes_ingreso = dias_en_mes_ingreso - fch_ingreso.day + 1
            _logger.info("Días trabajados en el mes de ingreso: %d", dias_trabajados_mes_ingreso)

            if dias_en_mes_ingreso == 31 and dias_trabajados_mes_ingreso <= 10:
                dif_dias = dif.days + 1
                _logger.info("Días ajustados para vacaciones truncas: %s", dif_dias)
            else:
                dif_dias = dif.days + 1
                _logger.info("Días para vacaciones truncas sin ajuste: %s", dif_dias)

            # 🔹 Ajuste especial para febrero
            if fch_ingreso.month == 2 and fch_cese.month == 3:
                es_bisiesto = (fch_ingreso.year % 4 == 0 and fch_ingreso.year % 100 != 0) or (
                        fch_ingreso.year % 400 == 0)
                if not es_bisiesto:
                    dif_dias += 1  # Febrero con 28 días, sumamos 2
                else:
                    dif_dias += 0  # Febrero con 29 días, sumamos 1
                _logger.info("Ajuste de febrero aplicado. Días corregidos: %s", dif_dias)

            vacaciones_anteriores = self.lbs_vac_trunca_anteriores(emp_id, sub_total)
            tot_vacaciones_anteriores = sum(vac['monto'] for vac in vacaciones_anteriores)
            _logger.info("Vacaciones anteriores acumuladas: %s", tot_vacaciones_anteriores)

            vacaciones_por_abonar_anos_monto = self.lbs_vac_trunca_ano_monto(sub_total, dif.years)
            vacaciones_por_abonar_meses_monto = self.lbs_vac_trunca_mes_monto(sub_total, dif.months)
            vacaciones_por_abonar_dias_monto = self.lbs_vac_trunca_dia_monto(sub_total, dif_dias)
            vacaciones_por_abonar_subtotal_monto = self.lbs_vac_trunca_subtotal_monto(
                vacaciones_por_abonar_anos_monto,
                vacaciones_por_abonar_meses_monto,
                vacaciones_por_abonar_dias_monto,
                tot_vacaciones_anteriores
            )
            _logger.info("Vacaciones subtotal por abonar: %s", vacaciones_por_abonar_subtotal_monto)

            porcentaje_afp = self.lbs_vac_trunca_porcentaje_afp_cese()
            _logger.info("Porcentaje AFP aplicado: %s", porcentaje_afp)

            vacaciones_por_abonar_afp_monto = self.lbs_vac_trunca_afp_monto(vacaciones_por_abonar_subtotal_monto,
                                                                            porcentaje_afp, emp_id)
            vacaciones_por_abonar_total_monto = self.lbs_vac_trunca_total_monto(vacaciones_por_abonar_subtotal_monto,
                                                                                vacaciones_por_abonar_afp_monto, emp_id)
            _logger.info("Vacaciones total por abonar: %s", vacaciones_por_abonar_total_monto)

            # Liquidación total
            liquidacion_total = self.lbs_liquidacion_total(cts_por_abonar_total_monto,
                                                           gratificacion_por_abonar_total_monto,
                                                           vacaciones_por_abonar_total_monto)
            _logger.info("Liquidación total calculada: %s", liquidacion_total)

            # # ** Llamada a calcular_articulo_57 SOLO si el total de LBS es mayor a 0 **
            # if liquidacion_total > 0:
            #     datos_art_57 = self.calcular_articulo_57(emp_id, liquidacion_total,
            #                                              gratificacion_por_abonar_total_monto,
            #                                              vacaciones_por_abonar_total_monto)
            #     _logger.info("Datos de Art. 57° calculados: %s", datos_art_57)
            # else:
            #     datos_art_57 = {}

            return {
                'cts_por_abonar_total_monto': cts_por_abonar_total_monto,
                'gratificacion_por_abonar_total_monto': gratificacion_por_abonar_total_monto,
                'vacaciones_por_abonar_subtotal_monto': vacaciones_por_abonar_subtotal_monto,
                'vacaciones_por_abonar_total_monto': vacaciones_por_abonar_total_monto,
                'liquidacion_total': liquidacion_total,
                # 'articulo_57': datos_art_57
            }
        except Exception as e:
            _logger.error("Error al calcular la liquidación para el empleado %s: %s", emp_id.name, str(e))
            raise

    # def calcular_articulo_57(self, emp_id, monto_lbs, gratificacion_trunca, vacaciones_truncas):
    #     """
    #     Calcula la compensación del Artículo 57° del Decreto Supremo N° 001-97-TR.
    #
    #     - Solo se ejecuta si `monto_lbs` es mayor a 0.
    #     - Calcula la renta acumulada del 2025.
    #     - Determina la 5ta categoría hasta marzo y la diferencia con la acumulada.
    #     """
    #
    #     _logger.info("Iniciando cálculo del Artículo 57° para el empleado %s", emp_id.name)
    #
    #     # Obtener montos personalizados desde los datos personales del empleado
    #     monto_art_57 = emp_id.monto_art_57  # Campo en el modelo hr.employee
    #     renta_5ta_art_57 = emp_id.renta_5ta_art_57  # Campo en el modelo hr.employee
    #
    #     _logger.info("Monto Art. 57° registrado: %s", monto_art_57)
    #     _logger.info("Renta 5ta Art. 57° registrada: %s", renta_5ta_art_57)
    #
    #     # 🔹 Paso 1: Calcular la renta acumulada del 2025
    #     renta_acumulada_2025 = (
    #             emp_id.ingreso_enero + emp_id.ingreso_febrero + emp_id.ingreso_marzo +
    #             gratificacion_trunca + vacaciones_truncas + monto_art_57
    #     )
    #
    #     _logger.info("Renta acumulada del 2025: %s", renta_acumulada_2025)
    #
    #     # 🔹 Paso 2: Calcular 5ta categoría hasta marzo basado en la nómina
    #     regla_5ta_categoria = self.env.ref('hr_payroll_community.hr_salary_rule_5TA')
    #     renta_5ta_hasta_marzo = regla_5ta_categoria.calcular_monto(renta_acumulada_2025)
    #
    #     _logger.info("Monto de 5ta hasta marzo: %s", renta_5ta_hasta_marzo)
    #
    #     # 🔹 Paso 3: Acumulación de 5ta categoría descontada hasta la fecha
    #     renta_5ta_acumulada = emp_id.renta_5ta_enero + emp_id.renta_5ta_febrero
    #
    #     _logger.info("5ta acumulada (enero + febrero): %s", renta_5ta_acumulada)
    #
    #     # 🔹 Paso 4: Determinar la diferencia de 5ta categoría para el Art. 57°
    #     renta_5ta_para_art_57 = renta_5ta_hasta_marzo - renta_5ta_acumulada
    #
    #     _logger.info("Renta 5ta determinada para Art. 57°: %s", renta_5ta_para_art_57)
    #
    #     # 🔹 Paso 5: Determinar el neto final del Art. 57°
    #     neto_art_57 = monto_art_57 - renta_5ta_para_art_57
    #
    #     _logger.info("Neto final del Artículo 57°: %s", neto_art_57)
    #
    #     return {
    #         'monto_art_57': monto_art_57,
    #         'renta_5ta_art_57': renta_5ta_art_57,
    #         'renta_acumulada_2025': renta_acumulada_2025,
    #         'renta_5ta_hasta_marzo': renta_5ta_hasta_marzo,
    #         'renta_5ta_para_art_57': renta_5ta_para_art_57,
    #         # 'neto_art_57': neto_art_57,
    #     }

    def lbs_get_tiempo_servicio(self, fch_fin, fch_ingreso):
        _logger.info("Iniciando cálculo de tiempo de servicio.")
        _logger.info("Fecha de ingreso: %s", fch_ingreso)
        _logger.info("Fecha de cese: %s", fch_fin)

        if fch_fin < fch_ingreso:
            raise UserError('La fecha de cese no puede ser anterior a la fecha de ingreso.')

        # 🔹 1. Cálculo inicial con relativedelta
        #Se solicita por orlando considerar el dia de fecha fin tmb dentro del calculo 08/09/2025
        diferencia = relativedelta(fch_fin + timedelta(days=1), fch_ingreso)
        anios = diferencia.years
        meses = diferencia.months
        dias = diferencia.days

        _logger.info("Diferencia inicial: %d años, %d meses, %d días", anios, meses, dias)

        # 🔹 2. Ajuste especial para febrero
        if fch_ingreso.month == 2 and fch_fin.month == 3:
            # Determinar si el año de ingreso fue bisiesto
            es_bisiesto = (fch_ingreso.year % 4 == 0 and fch_ingreso.year % 100 != 0) or (fch_ingreso.year % 400 == 0)
            if not es_bisiesto:
                dias += 1  # Si febrero tuvo 28 días, sumamos 2
            else:
                dias += 0  # Si febrero tuvo 29 días, sumamos 1

            _logger.info("Ajuste de febrero aplicado. Días corregidos: %d", dias)

        # 🔹 3. Construcción del resultado final
        tiempo_servicio = []
        if anios > 0:
            tiempo_servicio.append(f"{anios} años")
        if meses > 0:
            tiempo_servicio.append(f"{meses} meses")
        if dias > 0:
            tiempo_servicio.append(f"{dias} días")

        return " ".join(tiempo_servicio)

    # def lbs_get_tiempo_servicio(self, fch_fin, fch_ingreso):
    #     _logger.info("Iniciando cálculo de tiempo de servicio.")
    #     _logger.info("Fecha de ingreso: %s", fch_ingreso)
    #     _logger.info("Fecha de cese: %s", fch_fin)
    #
    #     if fch_fin < fch_ingreso:
    #         raise UserError('La fecha de cese no puede ser anterior a la fecha de ingreso.')
    #
    #     diferencia = relativedelta(fch_fin, fch_ingreso)
    #     _logger.info("Diferencia inicial: %d años, %d meses, %d días", diferencia.years, diferencia.months,
    #                  diferencia.days)
    #
    #     dias_mes_ingreso = (fch_ingreso + relativedelta(months=1, day=1)) - fch_ingreso
    #     dias_trabajados_mes_ingreso = dias_mes_ingreso.days
    #     dias_mes_cese = (fch_fin + relativedelta(day=31)).day
    #     dias_trabajados_mes_cese = fch_fin.day
    #
    #     _logger.info("Días trabajados mes de ingreso: %d", dias_trabajados_mes_ingreso)
    #     _logger.info("Días trabajados mes de cese: %d", dias_trabajados_mes_cese)
    #
    #     if dias_trabajados_mes_ingreso < 15 and dias_trabajados_mes_cese >= 15:
    #         diferencia.days += 1
    #         _logger.info("Se sumó un día debido a las condiciones específicas.")
    #
    #     _logger.info("Diferencia ajustada: %d años, %d meses, %d días", diferencia.years, diferencia.months,
    #                  diferencia.days)
    #
    #     tiempo_servicio = ''
    #     if diferencia.years > 0:
    #         tiempo_servicio += f"{diferencia.years} años "
    #     if diferencia.months > 0:
    #         tiempo_servicio += f"{diferencia.months} meses "
    #     if diferencia.days > 0:
    #         tiempo_servicio += f"{diferencia.days} días"
    #
    #     return tiempo_servicio.strip()

    # def lbs_get_tiempo_servicio(self, fch_fin, fch_ingreso):
    #     _logger.info("Iniciando cálculo de tiempo de servicio.")
    #     _logger.info("Fecha de ingreso: %s", fch_ingreso)
    #     _logger.info("Fecha de cese: %s", fch_fin)
    #
    #     # Validación de fechas
    #     if fch_fin < fch_ingreso:
    #         raise UserError('La fecha de cese no puede ser anterior a la fecha de ingreso.')
    #
    #     # Calcular la diferencia
    #     diferencia = relativedelta(fch_fin, fch_ingreso)
    #
    #     # Verificar y corregir días adicionales
    #     if diferencia.days > 30:
    #         diferencia = diferencia - relativedelta(days=1)
    #
    #     _logger.info("Diferencia calculada ajustada: %d años, %d meses, %d días", diferencia.years, diferencia.months,
    #                  diferencia.days)
    #
    #     # Construir el texto
    #     tiempo_servicio = ''
    #     if diferencia.years > 0:
    #         tiempo_servicio += f"{diferencia.years} años "
    #     if diferencia.months > 0:
    #         tiempo_servicio += f"{diferencia.months} meses "
    #     if diferencia.days > 0:
    #         tiempo_servicio += f"{diferencia.days} días"
    #
    #     return tiempo_servicio.strip()

    def lbs_get_sueldo_basico(self, contract_id):
        return contract_id.wage

    def lbs_get_asignacion_familiar(self, employee_id):
        asignacion_familiar_value = float(
            self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=113.0))

        return asignacion_familiar_value if employee_id.asignacion_familiar else 0

    def lbs_get_prom(self, employee_id):
        print('entra 1')
        hora_extra_prom = 0
        bono_prom = 0
        # SI ES MENOR A 6 MESES SE DEBE HACER UN PROMEDIO DE LOS MESES TRABJADOS, CASO CONTRARIO
        # SE DEBE LEER DEL HISTORICO
        planilla_cese_id = self.search([
            ('employee_id', '=', employee_id.id),
            ('planilla_cese', '=', True),
        ], order='date_from desc', limit=1)
        fecha_cese = False
        if not planilla_cese_id:
            print('entra 2')
            if self.env.context.get('fch_cese', False):
                fecha_cese = self.env.context.get('fch_cese')
            else:
                raise UserError('No se encontró la planilla de cese del empleado: {0}.'.format(employee_id.name))
        fecha_ingreso = employee_id.contract_id.first_contract_date
        if planilla_cese_id and not fecha_cese:
            print('entra 3')
            fecha_cese = planilla_cese_id.date_to
        tiempo_trabajado = relativedelta(fecha_cese, fecha_ingreso)
        total_meses = tiempo_trabajado.years * 12 + tiempo_trabajado.months

        print(fecha_cese, fecha_ingreso)
        if total_meses >= 6:
            print(total_meses)
            planilla_id = self.search([
                ('employee_id', '=', employee_id.id),
                ('planilla_cese', '=', False),
            ], order='date_from desc', limit=1)
            if planilla_id:
                hora_extra_prom = self.my_round(sum(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'hora').mapped('promedio')),3)
                bono_prom = self.get_bono_prom(planilla_id)
                print('hora prom',hora_extra_prom, bono_prom, planilla_id.name, planilla_id.id)

        else:
            print(total_meses, 'tiempo')
            planilla_ids = self.search([
                ('employee_id', '=', employee_id.id),
                ('planilla_cese', '=', False),
            ], order='date_from desc')
            if planilla_ids:
                ctd_planillas = len(planilla_ids)
                hora_extra_prom = self.my_round(planilla_ids[0].historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'hora').total / ctd_planillas, 2)
                bono_prom = self.get_bono_prom_menor_6_meses(planilla_ids[0], ctd_planillas)
                print('hora prom',ctd_planillas,hora_extra_prom, bono_prom, planilla_ids[0].name, planilla_ids[0].id)
        return hora_extra_prom, bono_prom

    def lbs_get_sub_total(self, sueldo_basico, asignacion_familiar, hora_extra_prom, bono_prom):
        return self.my_round(sueldo_basico + asignacion_familiar + hora_extra_prom + bono_prom, 2)

    # def lbs_get_grat_prom(self, employee_id, sub_total, sueldo_basico):
    #     ultima_gratificacion_ids = self.env['hr.payslip.line'].search([
    #         ('employee_id', '=', employee_id.id),
    #         ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
    #         ('slip_id.planilla_cese', '=', False),
    #         ('total', '>', 0),
    #     ]).sorted(lambda x: x.slip_id.date_to, reverse=True)
    #     if ultima_gratificacion_ids:
    #         return self.my_round(ultima_gratificacion_ids[0].total / 6, 2)
    #     else:
    #         return self.my_round(sub_total / 6, 2)

    def lbs_get_grat_prom(self, employee_id, sub_total, sueldo_basico):
        ultima_gratificacion_ids = self.env['hr.payslip.line'].search([
            ('employee_id', '=', employee_id.id),
            ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
            ('slip_id.planilla_cese', '=', False),
            ('total', '>', 0),
        ]).sorted(lambda x: x.slip_id.date_to, reverse=True)

        if ultima_gratificacion_ids:
            gratificacion = ultima_gratificacion_ids[0].total
        else:
            gratificacion = 0

        # Cálculo y redondeo en dos pasos
        promedio = gratificacion / 6
        promedio_redondeado = round(promedio, 3)  # Redondeamos a 3 decimales primero
        promedio_final = round(promedio_redondeado, 2)  # Luego a 2 decimales

        return promedio_final

    def lbs_get_total(self, sub_total, grat_prom):
        return self.my_round(sub_total + grat_prom, 2)

    def lbs_cts(self, fch_ingreso, fch_cese):
        _logger.info("Calculando CTS para el periodo de ingreso: %s a cese: %s", fch_ingreso, fch_cese)

        if 5 <= int(fch_cese.month) <= 10:
            _logger.info("El mes de cese (%s) se encuentra entre mayo y octubre.", fch_cese.month)
            fch_por_abonar = dateutil.parser.parse('{0}-05-01'.format(fch_cese.strftime('%Y'))).date()
            fch_fin_abono = '30/04/{0}'.format(fch_cese.strftime('%Y'))

            if fch_cese.month == 5:
                fch_fin_abono = '31/10/{0}'.format(int(fch_cese.strftime('%Y')) - 1)
                _logger.info("El mes de cese es mayo, ajustando la fecha de fin de abono a %s", fch_fin_abono)

            if fch_ingreso < dateutil.parser.parse(fch_fin_abono).date():
                _logger.info("El ingreso (%s) es anterior a la fecha de fin de abono (%s).", fch_ingreso, fch_fin_abono)
                cts_abonada = 'DEL {0} AL {1}'.format(fch_ingreso.strftime('%d/%m/%Y'), fch_fin_abono)
                fch_inicio_por_abonar = '01/05/{0}'.format(fch_cese.strftime('%Y'))

                if fch_cese.month == 5:
                    fch_inicio_por_abonar = '01/11/{0}'.format(int(fch_cese.strftime('%Y')) - 1)
                    fch_por_abonar = dateutil.parser.parse('{0}-11-01'.format(int(fch_cese.strftime('%Y')) - 1)).date()
                    _logger.info(
                        "Ajustando fechas para el mes de cese mayo: Inicio por abonar: %s, Fecha por abonar: %s",
                        fch_inicio_por_abonar, fch_por_abonar)

                cts_por_abonar = 'DEL {0} AL {1}'.format(fch_inicio_por_abonar, fch_cese.strftime('%d/%m/%Y'))
            else:
                _logger.info("El ingreso (%s) es posterior a la fecha de fin de abono (%s).", fch_ingreso,
                             fch_fin_abono)
                cts_abonada = ''
                fch_por_abonar = fch_ingreso
                fch_inicio_por_abonar = '{0}'.format(fch_ingreso.strftime('%d/%m/%Y'))
                cts_por_abonar = 'DEL {0} AL {1}'.format(fch_inicio_por_abonar, fch_cese.strftime('%d/%m/%Y'))
        else:
            _logger.info("El mes de cese (%s) no está entre mayo y octubre.", fch_cese.month)
            ano_cts = int(fch_cese.year) if int(fch_cese.month) >= 11 else int(fch_cese.year) - 1
            _logger.info("Año CTS calculado: %s", ano_cts)

            fch_por_abonar = dateutil.parser.parse('{0}-11-01'.format(ano_cts)).date()
            fch_fin_abono = '31/10/{0}'.format(ano_cts)

            if fch_cese.month == 11:
                fch_fin_abono = '30/04/{0}'.format(ano_cts)
                _logger.info("El mes de cese es noviembre, ajustando la fecha de fin de abono a %s", fch_fin_abono)

            if fch_ingreso < dateutil.parser.parse(fch_fin_abono).date():
                _logger.info("El ingreso (%s) es anterior a la fecha de fin de abono (%s).", fch_ingreso, fch_fin_abono)
                cts_abonada = 'DEL {0} AL {1}'.format(fch_ingreso.strftime('%d/%m/%Y'), fch_fin_abono)
                fch_inicio_por_abonar = '01/11/{0}'.format(ano_cts)

                if fch_cese.month == 11:
                    fch_inicio_por_abonar = '01/05/{0}'.format(ano_cts)
                    fch_por_abonar = dateutil.parser.parse('{0}-05-01'.format(ano_cts)).date()
                    _logger.info(
                        "Ajustando fechas para el mes de cese noviembre: Inicio por abonar: %s, Fecha por abonar: %s",
                        fch_inicio_por_abonar, fch_por_abonar)

                cts_por_abonar = 'DEL {0} AL {1}'.format(fch_inicio_por_abonar, fch_cese.strftime('%d/%m/%Y'))
            else:
                _logger.info("El ingreso (%s) es posterior a la fecha de fin de abono (%s).", fch_ingreso,
                             fch_fin_abono)
                cts_abonada = ''
                fch_por_abonar = fch_ingreso
                fch_inicio_por_abonar = '{0}'.format(fch_ingreso.strftime('%d/%m/%Y'))
                cts_por_abonar = 'DEL {0} AL {1}'.format(fch_inicio_por_abonar, fch_cese.strftime('%d/%m/%Y'))

        _logger.info("Resultado final: Fecha por abonar: %s, CTS abonada: %s, CTS por abonar: %s", fch_por_abonar,
                     cts_abonada, cts_por_abonar)
        return fch_por_abonar, cts_abonada, cts_por_abonar

    def lbs_cts_meses_texto(self, total, meses):
        if meses == 1:
            cts_por_abonar_meses = 'POR UN (1) MES'
        else:
            cts_por_abonar_meses = 'POR {0} ({1}) MESES'.format(num2words(meses, lang='es').title().upper(), meses)
        cts_por_abonar_meses_formula = '= {0} / 12 x {1}'.format(self.my_round(total, 2), meses)
        return cts_por_abonar_meses, cts_por_abonar_meses_formula

    def lbs_cts_meses_monto(self, total, meses):
        return self.my_round(total / 12 * meses, 2)

    def lbs_cts_dias_texto(self, total, dias):
        if dias == 1:
            cts_por_abonar_dias = 'POR UN (1) DÍA'
        else:
            cts_por_abonar_dias = 'POR {0} ({1}) DÍAS'.format(num2words(dias, lang='es').title().upper(), dias)
        cts_por_abonar_dias_formula = '= {0} / 360 x {1}'.format(self.my_round(total, 2), dias)
        return cts_por_abonar_dias, cts_por_abonar_dias_formula

    def lbs_cts_dias_monto(self, total, dias):
        return self.my_round(total / 360 * dias, 2)

    def lbs_cts_descuento_texto(self, total, employee_id, fch_cese):
        fch_por_abonar, _, cts_por_abonar = self.lbs_cts(employee_id.contract_id.first_contract_date, fch_cese)
        _logger.info("Calculando descuento de CTS para el empleado %s", employee_id.name)
        _logger.info("Rango de CTS por abonar: %s (Inicio: %s, Fin: %s)", cts_por_abonar, fch_por_abonar, fch_cese)

        leave_type_ids = self.env['hr.leave.type'].search([('unpaid', '=', True),('request_unit', '=', 'day')
                                                           ])
        _logger.info("Tipos de ausencia no remunerada encontrados: %s", leave_type_ids.mapped('name'))

        leave_ids = self.env['hr.leave'].search([
            ('holiday_status_id', 'in', leave_type_ids.ids),
            ('employee_id', '=', employee_id.id),
            ('request_date_from', '>=', fch_por_abonar),
            ('request_date_to', '<=', fch_cese),
        ])
        _logger.info("Ausencias no remuneradas encontradas en el periodo de CTS por abonar: %s",
                     [(l.name, l.request_date_from, l.request_date_to) for l in leave_ids])

        cts_descuento_dias = 0
        for leave_id in leave_ids:
            diferencia = (leave_id.request_date_to - leave_id.request_date_from).days + 1
            cts_descuento_dias += diferencia
            _logger.info("Procesando ausencia '%s': %d días", leave_id.name, diferencia)

        if cts_descuento_dias == 1:
            cts_descuento_dias_texto = 'DESCUENTO UN (1) DÍA'
        else:
            cts_descuento_dias_texto = 'DESCUENTO {0} ({1}) DÍAS'.format(
                num2words(cts_descuento_dias, lang='es').title().upper(), cts_descuento_dias)

        cts_descuento_formula = '= {0} / 360 x {1}'.format(self.my_round(total, 2), cts_descuento_dias)
        _logger.info("Días no remunerados totales en el periodo faltante: %d", cts_descuento_dias)
        _logger.info("Fórmula de descuento: %s", cts_descuento_formula)

        return cts_descuento_dias, cts_descuento_dias_texto, cts_descuento_formula

    # def lbs_cts_descuento_texto(self, total, employee_id, fch_cese):
    #     _logger.info("Calculando descuento de CTS para el empleado %s", employee_id.name)
    #     _logger.info("Fecha de cese: %s, Sueldo total: %s", fch_cese, total)
    #
    #     inicio_mes = fch_cese.replace(day=1)
    #     _logger.info("Inicio del mes: %s", inicio_mes)
    #
    #     leave_type_ids = self.env['hr.leave.type'].search([
    #         ('unpaid', '=', True),
    #     ])
    #     _logger.info("Tipos de ausencia no remunerada encontrados: %s", leave_type_ids.mapped('name'))
    #
    #     leave_ids = self.env['hr.leave'].search([
    #         ('holiday_status_id', 'in', leave_type_ids.ids),
    #         ('employee_id', '=', employee_id.id),
    #         ('request_date_from', '>=', inicio_mes),
    #         ('request_date_to', '<=', fch_cese),
    #     ])
    #     _logger.info("Ausencias no remuneradas encontradas: %s",
    #                  [(leave.name, leave.request_date_from, leave.request_date_to) for leave in leave_ids])
    #
    #     cts_descuento_dias = 0
    #     cts_descuento_dias_texto = ''
    #     cts_descuento_formula = ''
    #
    #     if leave_ids:
    #         for leave_id in leave_ids:
    #             diferencia = (leave_id.request_date_to - leave_id.request_date_from).days + 1
    #             cts_descuento_dias += diferencia
    #             _logger.info("Procesando ausencia '%s': %s días", leave_id.name, diferencia)
    #
    #         if cts_descuento_dias == 1:
    #             cts_descuento_dias_texto = 'DESCUENTO UN (1) DÍA'
    #         else:
    #             cts_descuento_dias_texto = 'DESCUENTO {0} ({1}) DÍAS'.format(
    #                 num2words(cts_descuento_dias, lang='es').title().upper(),
    #                 cts_descuento_dias
    #             )
    #         _logger.info("Días no remunerados totales: %s", cts_descuento_dias)
    #
    #         cts_descuento_formula = '= {0} / 360 x {1}'.format(self.my_round(total, 2), cts_descuento_dias)
    #         _logger.info("Fórmula de descuento: %s", cts_descuento_formula)
    #     else:
    #         _logger.info("No se encontraron ausencias no remuneradas en el rango de fechas.")
    #
    #     return cts_descuento_dias, cts_descuento_dias_texto, cts_descuento_formula

    def lbs_cts_descuento_monto(self, total, cts_descuento_dias):
        return self.my_round(total / 360 * cts_descuento_dias, 2)

    def lbs_cts_total(self, cts_por_abonar_meses_monto, cts_por_abonar_dias_monto, cts_descuento_monto):
        return self.my_round(cts_por_abonar_meses_monto + cts_por_abonar_dias_monto - cts_descuento_monto, 2)

    # def lbs_grat_truca(self, fch_cese):
    #     if int(fch_cese.month) >= 7:
    #         fch_por_abonar = dateutil.parser.parse('{0}-07-01'.format(fch_cese.strftime('%Y'))).date()
    #         gratificacion_por_abonar = 'DEL 01/07/{0} AL {1}'.format(fch_cese.strftime('%Y'), fch_cese.strftime('%d/%m/%Y'))
    #     else:
    #         fch_por_abonar = dateutil.parser.parse('{0}-01-01'.format(fch_cese.strftime('%Y'))).date()
    #         gratificacion_por_abonar = 'DEL 01/01/{0} AL {1}'.format(fch_cese.strftime('%Y'), fch_cese.strftime('%d/%m/%Y'))
    #     return fch_por_abonar, gratificacion_por_abonar

    def lbs_grat_truca(self, fch_cese, fch_ingreso, employee_id):
        """
        Calcula la gratificación trunca en función del tiempo trabajado.

        - Si existe una gratificación previa con la regla salarial 'GRATPROP', se usa la lógica original (enero/julio).
        - Si NO hay gratificación previa, se usa la fecha de inicio del contrato.
        """

        _logger.info("━━━━━━━━━━ GRAT TRUNCA (INICIO) ━━━━━━━━━━")
        _logger.info("Empleado: %s", employee_id.name)
        _logger.info("Fecha ingreso: %s | Fecha cese: %s", fch_ingreso, fch_cese)

        # Buscar gratificaciones previas
        ultima_gratificacion_ids = self.env['hr.payslip.line'].search([
            ('slip_id.employee_id.id', '=', employee_id.id),
            ('code', '=', 'GRATPROP'),
        ])

        _logger.info("🔍 Gratificaciones encontradas: %s", len(ultima_gratificacion_ids))

        # Mostrar algunas para debug (evita log infinito)
        for line in ultima_gratificacion_ids[:3]:
            _logger.info(
                "   ↳ Payslip: %s | Fecha: %s | Total: %s",
                line.slip_id.name,
                line.slip_id.date_to,
                line.total
            )

        ultima_payslip = ultima_gratificacion_ids[0].slip_id.date_to if ultima_gratificacion_ids else None

        _logger.info("📄 Última gratificación detectada (date_to): %s", ultima_payslip)

        if ultima_payslip:
            _logger.info("✅ Caso: EXISTE gratificación previa → lógica enero/julio")

            if int(fch_cese.month) >= 7:
                fch_por_abonar = dateutil.parser.parse(f'{fch_cese.year}-07-01').date()
                gratificacion_por_abonar = f'DEL 01/07/{fch_cese.year} AL {fch_cese.strftime("%d/%m/%Y")}'
                _logger.info("📆 Periodo seleccionado: JULIO - DICIEMBRE")
            else:
                fch_por_abonar = dateutil.parser.parse(f'{fch_cese.year}-01-01').date()
                gratificacion_por_abonar = f'DEL 01/01/{fch_cese.year} AL {fch_cese.strftime("%d/%m/%Y")}'
                _logger.info("📆 Periodo seleccionado: ENERO - JUNIO")

        else:
            _logger.warning("⚠️ Caso: NO existe gratificación previa → usa fecha ingreso")
            fch_por_abonar = fch_ingreso
            gratificacion_por_abonar = f'DEL {fch_por_abonar.strftime("%d/%m/%Y")} AL {fch_cese.strftime("%d/%m/%Y")}'

        _logger.info("📅 Fecha por abonar FINAL: %s", fch_por_abonar)
        _logger.info("🧾 Texto rango: %s", gratificacion_por_abonar)
        _logger.info("━━━━━━━━━━ GRAT TRUNCA (FIN) ━━━━━━━━━━")

        return fch_por_abonar, gratificacion_por_abonar



    def lbs_grat_truca_meses_texto(self, sub_total, meses):
        if meses == 1:
            gratificacion_por_abonar_meses = 'POR UN (1) MES'
        else:
            gratificacion_por_abonar_meses = 'POR {0} ({1}) MESES'.format(num2words(meses, lang='es').title().upper(), meses)
        gratificacion_por_abonar_meses_formula = '= {0} / 6 x {1}'.format(self.my_round(sub_total, 2), meses)
        return gratificacion_por_abonar_meses, gratificacion_por_abonar_meses_formula

    def lbs_grat_truca_meses_monto(self, sub_total, meses):
        return self.my_round(sub_total / 6 * meses, 2)

    def lbs_grat_truca_dias_texto(self, sub_total, dias):
        if dias == 1:
            gratificacion_por_abonar_dias = 'POR UN (1) DÍA'
        else:
            gratificacion_por_abonar_dias = 'POR {0} ({1}) DÍAS'.format(num2words(dias, lang='es').title().upper(), dias)
        gratificacion_por_abonar_dias_formula = '= {0} / 180 x {1}'.format(self.my_round(sub_total, 2), dias)
        return gratificacion_por_abonar_dias, gratificacion_por_abonar_dias_formula

    def lbs_grat_truca_dias_monto(self, sub_total, dias):
        return self.my_round(sub_total / 180 * dias, 2)

    def lbs_grat_truca_descuento_texto(self, total, employee_id, fch_cese):
        # Determinar el inicio del semestre en función del mes de cese
        if fch_cese.month in [1, 2, 3, 4, 5, 6]:
            inicio_mes = fch_cese.replace(month=1, day=1)  # Inicio del primer semestre
        else:
            inicio_mes = fch_cese.replace(month=7, day=1)  # Inicio del segundo semestre

        cierre_ultima_nomina = self.env['hr.payslip'].search([
            ('employee_id', '=', employee_id.id),
            ('state', '=', 'done'),
        ], order='date_to desc', limit=1).date_to

        if not cierre_ultima_nomina:
            print("No se encontró el cierre de la última nómina para el empleado %s." % employee_id.name)

        _logger.info("Calculando descuento de gratificación truncas para el empleado %s", employee_id.name)
        _logger.info("Rango de fechas: inicio_mes=%s, fch_cese=%s", inicio_mes, fch_cese)

        # Buscar tipos de ausencia no remunerada
        leave_type_ids = self.env['hr.leave.type'].search([
            ('unpaid', '=', True),
            ('request_unit', '=', 'day'),
        ])

        _logger.info("Tipos de ausencia no remunerada (unpaid=True): %s", leave_type_ids.mapped('name'))

        # Buscar ausencias dentro del rango de fechas
        leave_ids = self.env['hr.leave'].search([
            ('holiday_status_id', 'in', leave_type_ids.ids),
            ('employee_id', '=', employee_id.id),
            ('request_date_from', '>=', inicio_mes),
            ('request_date_to', '<=', fch_cese),
        ])

        gratificacion_descuento_dias = 0
        gratificacion_descuento_dias_texto = ''
        gratificacion_descuento_formula = ''

        if leave_ids:
            for leave_id in leave_ids:
                if leave_id.request_date_from and leave_id.request_date_to:
                    try:
                        diferencia = (leave_id.request_date_to - leave_id.request_date_from).days + 1
                        gratificacion_descuento_dias += diferencia

                        _logger.info("Procesando ausencia '%s': desde %s hasta %s, días=%d",
                                     leave_id.name, leave_id.request_date_from, leave_id.request_date_to, diferencia)
                    except Exception as e:
                        _logger.error("Error al calcular días para la ausencia '%s': %s", leave_id.name, str(e))
                        raise ValidationError(
                            "Error al calcular los días para la ausencia '%s'. Verifique las fechas." % leave_id.name)
                else:
                    _logger.warning("La ausencia '%s' tiene fechas inválidas o incompletas: desde %s hasta %s",
                                    leave_id.name, leave_id.request_date_from, leave_id.request_date_to)

            if gratificacion_descuento_dias == 1:
                gratificacion_descuento_dias_texto = 'DESCUENTO UN (1) DÍA'
            else:
                gratificacion_descuento_dias_texto = 'DESCUENTO {0} ({1}) DÍAS'.format(
                    num2words(gratificacion_descuento_dias, lang='es').title().upper(), gratificacion_descuento_dias
                )

            gratificacion_descuento_formula = '= {0} / 180 x {1}'.format(
                self.my_round(total, 2), gratificacion_descuento_dias
            )

            _logger.info("Descuento calculado: días=%d, texto='%s', fórmula='%s'",
                         gratificacion_descuento_dias, gratificacion_descuento_dias_texto,
                         gratificacion_descuento_formula)
        else:
            _logger.info("No se encontraron ausencias completas aplicables para el rango de fechas.")

        return gratificacion_descuento_dias, gratificacion_descuento_dias_texto, gratificacion_descuento_formula

    def lbs_grat_truca_descuento_monto(self, sub_total, gratificacion_descuento_dias):
        return self.my_round(sub_total / 180 * gratificacion_descuento_dias, 2)

    def gratificacion_por_abonar_dias_monto(self, sub_total, dias):
        return self.my_round(sub_total / 180 * dias, 2)

    def lbs_grat_truca_subtotal(self, gratificacion_por_abonar_meses_monto, gratificacion_por_abonar_dias_monto, gratificacion_descuento_monto):
        return gratificacion_por_abonar_meses_monto + gratificacion_por_abonar_dias_monto - gratificacion_descuento_monto

    def lbs_grat_truca_bonificacion(self, employee_id, gratificacion_por_abonar_subtotal_monto):
        if employee_id.eps:
            return self.my_round(gratificacion_por_abonar_subtotal_monto * 0.0675, 2)
        elif employee_id.essalud:
            return self.my_round(gratificacion_por_abonar_subtotal_monto * 0.09, 2)

    def lbs_grat_truca_total(self, gratificacion_por_abonar_subtotal_monto, gratificacion_por_abonar_bonificacion):
        return self.my_round(gratificacion_por_abonar_subtotal_monto + gratificacion_por_abonar_bonificacion, 2)

    def lbs_vac_trunca(self, fch_ingreso, fch_cese):
        ano_cese = int(fch_cese.strftime('%Y'))
        if fch_ingreso.replace(year=ano_cese) <= fch_cese:
            fch_por_abonar = fch_ingreso.replace(year=ano_cese)
            print('fecha por abonar', fch_por_abonar)
        else:
            fch_por_abonar = fch_ingreso.replace(year=ano_cese - 1)
        vacaciones_por_abonar = 'DEL {0} AL {1}'.format(fch_por_abonar.strftime('%d/%m/%Y'),
                                                        fch_cese.strftime('%d/%m/%Y'))
        return fch_por_abonar, vacaciones_por_abonar

    def lbs_vac_trunca_anteriores(self, employee_id, sub_total):
        vac_trunca_anteriores = []
        periodo_vacacional_ids = self.env['hr.periodo.vacacional'].search([
            ('employee_id', '=', employee_id.id),
            ('disponibles', '>', 0),
        ]).sorted(lambda o: o.ano_id.name)
        for periodo_vacacional_id in periodo_vacacional_ids:
            dias = periodo_vacacional_id.disponibles
            vac_trunca_anteriores.append({
                'periodo_texto': 'DEL {0} AL {1}'.format(periodo_vacacional_id.fecha_inicio.strftime('%d/%m/%Y'), periodo_vacacional_id.fecha_fin.strftime('%d/%m/%Y')),
                'cantidad_texto': 'POR {0} ({1}) DÍAS'.format(num2words(dias, lang='es').upper(), dias),
                'formula_texto': '= {0} / 30 x {1}'.format(self.my_round(sub_total, 2), dias),
                'monto': self.my_round(sub_total / 30 * dias, 2),
            })
        return vac_trunca_anteriores

    def lbs_vac_trunca_ano_texto(self, sub_total, anos):
        if anos == 1:
            vacaciones_por_abonar_anos = 'POR UN (1) AÑO'
        else:
            vacaciones_por_abonar_anos = 'POR {0} ({1}) AÑOS'.format(num2words(anos, lang='es').upper(), anos)
        vacaciones_por_abonar_anos_formula = '= {0} x {1}'.format(self.my_round(sub_total, 2), anos)
        return vacaciones_por_abonar_anos, vacaciones_por_abonar_anos_formula

    def lbs_vac_trunca_ano_monto(self, sub_total, anos):
        return self.my_round(sub_total * anos, 2)

    def lbs_vac_trunca_mes_texto(self, sub_total, meses):
        if meses == 1:
            vacaciones_por_abonar_meses = 'POR UN (1) MES'
        else:
            vacaciones_por_abonar_meses = 'POR {0} ({1}) MESES'.format(num2words(meses, lang='es').upper(), meses)
        vacaciones_por_abonar_meses_formula = '= {0} / 12 x {1}'.format(self.my_round(sub_total, 2), meses)
        return vacaciones_por_abonar_meses, vacaciones_por_abonar_meses_formula

    def lbs_vac_trunca_mes_monto(self, sub_total, meses):
        return self.my_round(sub_total / 12 * meses, 2)

    def lbs_vac_trunca_dia_texto(self, sub_total, dias):
        if dias == 1:
            vacaciones_por_abonar_dias = 'POR UN (1) DIA'
        else:
            vacaciones_por_abonar_dias = 'POR {0} ({1}) DIAS'.format(num2words(dias, lang='es').upper(), dias)
        vacaciones_por_abonar_dias_formula = '= {0} / 360 x {1}'.format(self.my_round(sub_total, 2), dias)
        return vacaciones_por_abonar_dias, vacaciones_por_abonar_dias_formula

    def lbs_vac_trunca_dia_monto(self, sub_total, dias):
        return self.my_round(sub_total / 360 * dias, 2)

    def lbs_vac_trunca_subtotal_monto(self, vacaciones_por_abonar_anos_monto, vacaciones_por_abonar_meses_monto, vacaciones_por_abonar_dias_monto, tot_vacaciones_anteriores):
        return vacaciones_por_abonar_anos_monto + vacaciones_por_abonar_meses_monto + vacaciones_por_abonar_dias_monto + tot_vacaciones_anteriores

    def lbs_vac_trunca_porcentaje_afp_cese(self):
        _logger.info("Iniciando cálculo del porcentaje AFP para el empleado %s", self.employee_id.name)

        if 'porcentaje_afp' in self.env.context:
            _logger.info("Porcentaje AFP encontrado en el contexto: %s", self.env.context['porcentaje_afp'])
            return self.env.context['porcentaje_afp']

        porcentaje_afp = 0.13  # Valor por defecto
        _logger.info("Porcentaje AFP inicializado con valor por defecto: %s", porcentaje_afp)

        if self.employee_id.sistema_pension == 'afp':
            _logger.info("El empleado está en el sistema de AFP. Calculando porcentaje personalizado.")

            afp_nombre = self.employee_id.afp_id.name
            afp_mixta = self.employee_id.mixta
            _logger.info("AFP del empleado: %s, Sistema mixto: %s", afp_nombre, afp_mixta)

            afp_id = self.afp_ids.filtered(lambda x: x.code == afp_nombre)

            if not afp_id:
                _logger.error("No se encontró la AFP '%s' del empleado.", afp_nombre)
                raise UserError('No se encontró la AFP del empleado')

            if len(afp_id) > 1:
                _logger.error("Se encontró más de una AFP para el código '%s'.", afp_nombre)
                raise UserError('Se encontró más de una AFP del empleado')

            _logger.info("AFP encontrada: %s", afp_id.id)

            porcentaje_afp = afp_id.aporte_obligatorio + afp_id.prima_seguro
            _logger.info("Porcentaje base (aporte obligatorio + prima seguro): %s", porcentaje_afp)

            if not afp_mixta:
                porcentaje_afp += afp_id.comision_flujo
                _logger.info("Sumando comisión flujo: %s. Nuevo porcentaje: %s", afp_id.comision_flujo, porcentaje_afp)

            porcentaje_afp = self.my_round(porcentaje_afp / 100, 4)
            _logger.info("Porcentaje AFP final redondeado: %s", porcentaje_afp)
        else:
            _logger.info("El empleado no está en AFP. Se mantiene el porcentaje por defecto: %s", porcentaje_afp)

        _logger.info("Cálculo de porcentaje AFP finalizado: %s", porcentaje_afp)
        return porcentaje_afp

    def lbs_vac_trunca_porcentaje_afp(self, employee_id):
        _logger.info("Iniciando cálculo del porcentaje AFP para el empleado %s", employee_id.name)

        planilla_cese_id = self.search([
            ('employee_id', '=', employee_id.id),
            ('planilla_cese', '=', True),
        ], order='date_from desc', limit=1)

        if not planilla_cese_id:
            raise UserError('No se encontró la boleta de cese del empleado')

        porcentaje_afp = 0.13
        nombre_afp = 'ONP'
        _logger.info("Porcentaje inicial: %s, Nombre AFP inicial: %s", porcentaje_afp, nombre_afp)

        if employee_id.sistema_pension == 'afp':
            afp_nombre = employee_id.afp_id.name
            nombre_afp = 'AFP {0}'.format(afp_nombre)
            afp_mixta = employee_id.mixta
            _logger.info("Sistema de pensión: AFP, Nombre AFP: %s, Mixta: %s", afp_nombre, afp_mixta)

            afp_id = planilla_cese_id.afp_ids.filtered(lambda x: x.code == afp_nombre)

            if not afp_id:
                raise UserError('No se encontró la AFP del empleado')
            if len(afp_id) > 1:
                raise UserError('Se encontró más de una AFP del empleado')

            porcentaje_afp = afp_id.aporte_obligatorio + afp_id.prima_seguro
            _logger.info("Aporte obligatorio: %s, Prima seguro: %s, Porcentaje acumulado: %s",
                         afp_id.aporte_obligatorio, afp_id.prima_seguro, porcentaje_afp)

            if not afp_mixta:
                porcentaje_afp += afp_id.comision_flujo
                _logger.info("Comisión flujo: %s, Nuevo porcentaje acumulado: %s", afp_id.comision_flujo,
                             porcentaje_afp)

            porcentaje_afp = self.my_round(porcentaje_afp / 100, 4)
            _logger.info("Porcentaje AFP final redondeado: %s", porcentaje_afp)
        else:
            _logger.info("El empleado pertenece a ONP. Porcentaje final: %s", porcentaje_afp)

        return nombre_afp, porcentaje_afp

    def lbs_vac_trunca_afp_monto(self, vacaciones_por_abonar_subtotal_monto, porcentaje_afp, emp_id):
        return self.my_round((vacaciones_por_abonar_subtotal_monto * porcentaje_afp), 2)

    def lbs_vac_trunca_total_monto(self, vacaciones_por_abonar_subtotal_monto, vacaciones_por_abonar_afp_monto, emp_id):
        return self.my_round(vacaciones_por_abonar_subtotal_monto - vacaciones_por_abonar_afp_monto, 2)

    def lbs_liquidacion_total(self, cts_por_abonar_total_monto, gratificacion_por_abonar_total_monto, vacaciones_por_abonar_total_monto):
        return self.my_round(cts_por_abonar_total_monto + gratificacion_por_abonar_total_monto + vacaciones_por_abonar_total_monto, 2)

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)

    @api.model
    def _get_payslip_lines(self, contract_ids, payslip_id):

        def _sum_salary_rule_category(localdict, category, amount):
            if category.parent_id:
                localdict = _sum_salary_rule_category(localdict, category.parent_id, amount)
            localdict['categories'].dict[category.code] = category.code in localdict['categories'].dict and \
                                                          localdict['categories'].dict[category.code] + amount or amount
            return localdict

        class BrowsableObject(object):
            def __init__(self, employee_id, dict, env):
                self.employee_id = employee_id
                self.dict = dict
                self.env = env

            def __getattr__(self, attr):
                return attr in self.dict and self.dict.__getitem__(attr) or 0.0

        class InputLine(BrowsableObject):
            """a class that will be used into the python code, mainly for usability purposes"""

            def sum(self, code, from_date, to_date=None):
                if to_date is None:
                    to_date = fields.Date.today()
                self.env.cr.execute("""
                    SELECT sum(amount) as sum
                    FROM hr_payslip as hp, hr_payslip_input as pi
                    WHERE hp.employee_id = %s AND hp.state = 'done'
                    AND hp.date_from >= %s AND hp.date_to <= %s AND hp.id = pi.payslip_id AND pi.code = %s""",
                                    (self.employee_id, from_date, to_date, code))
                return self.env.cr.fetchone()[0] or 0.0

        class HistoricoLine(BrowsableObject):
            def sum(self, code, from_date, to_date=None):
                if to_date is None:
                    to_date = fields.Date.today()
                self.env.cr.execute("""
                    SELECT sum(total) as sum
                    FROM hr_payslip as hp, hr_payslip_historico as ph
                    WHERE hp.employee_id = %s AND hp.state = 'done'
                    AND hp.date_from >= %s AND hp.date_to <= %s AND hp.id = ph.payslip_id AND ph.code = %s""",
                                    (self.employee_id, from_date, to_date, code))
                return self.env.cr.fetchone()[0] or 0.0

        class AFPLine(BrowsableObject):
            def sum(self, code, from_date, to_date=None):
                if to_date is None:
                    to_date = fields.Date.today()
                self.env.cr.execute("""
                    SELECT sum(total) as sum
                    FROM hr_payslip as hp, hr_payslip_afp as pafp
                    WHERE hp.employee_id = %s AND hp.state = 'done'
                    AND hp.date_from >= %s AND hp.date_to <= %s AND hp.id = pafp.payslip_id AND pafp.code = %s""",
                                    (self.employee_id, from_date, to_date, code))
                return self.env.cr.fetchone()[0] or 0.0

        class WorkedDays(BrowsableObject):
            """a class that will be used into the python code, mainly for usability purposes"""

            def _sum(self, code, from_date, to_date=None):
                if to_date is None:
                    to_date = fields.Date.today()
                self.env.cr.execute("""
                    SELECT sum(number_of_days) as number_of_days, sum(number_of_hours) as number_of_hours
                    FROM hr_payslip as hp, hr_payslip_worked_days as pi
                    WHERE hp.employee_id = %s AND hp.state = 'done'
                    AND hp.date_from >= %s AND hp.date_to <= %s AND hp.id = pi.payslip_id AND pi.code = %s""",
                                    (self.employee_id, from_date, to_date, code))
                return self.env.cr.fetchone()

            def sum(self, code, from_date, to_date=None):
                res = self._sum(code, from_date, to_date)
                return res and res[0] or 0.0

            def sum_hours(self, code, from_date, to_date=None):
                res = self._sum(code, from_date, to_date)
                return res and res[1] or 0.0

        class Payslips(BrowsableObject):
            """a class that will be used into the python code, mainly for usability purposes"""

            def sum(self, code, from_date, to_date=None):
                if to_date is None:
                    to_date = fields.Date.today()
                self.env.cr.execute("""SELECT sum(case when hp.credit_note = False then (pl.total) else (-pl.total) end)
                            FROM hr_payslip as hp, hr_payslip_line as pl
                            WHERE hp.employee_id = %s AND hp.state = 'done'
                            AND hp.date_from >= %s AND hp.date_to <= %s AND hp.id = pl.slip_id AND pl.code = %s""",
                                    (self.employee_id, from_date, to_date, code))
                res = self.env.cr.fetchone()
                return res and res[0] or 0.0

        # we keep a dict with the result because a value can be overwritten by another rule with the same code
        result_dict = {}
        rules_dict = {}
        worked_days_dict = {}
        inputs_dict = {}
        historico_dict = {}
        afp_dict = {}
        blacklist = []
        payslip = self.env['hr.payslip'].browse(payslip_id)
        for worked_days_line in payslip.worked_days_line_ids:
            worked_days_dict[worked_days_line.code] = worked_days_line
        for input_line in payslip.input_line_ids:
            inputs_dict[input_line.code] = input_line
        for historico_line in payslip.historico_ids:
            historico_dict[historico_line.code] = historico_line
        for afp_line in payslip.afp_ids:
            afp_dict[afp_line.code] = afp_line

        categories = BrowsableObject(payslip.employee_id.id, {}, self.env)
        inputs = InputLine(payslip.employee_id.id, inputs_dict, self.env)
        historicos = HistoricoLine(payslip.employee_id.id, historico_dict, self.env)
        afp = AFPLine(payslip.employee_id.id, afp_dict, self.env)
        worked_days = WorkedDays(payslip.employee_id.id, worked_days_dict, self.env)
        payslips = Payslips(payslip.employee_id.id, payslip, self.env)
        rules = BrowsableObject(payslip.employee_id.id, rules_dict, self.env)

        baselocaldict = {'categories': categories, 'rules': rules, 'payslip': payslips, 'worked_days': worked_days,
                         'inputs': inputs, 'historicos': historicos, 'afp': afp}
        # get the ids of the structures on the contracts and their parent id as well
        contracts = self.env['hr.contract'].browse(contract_ids)
        if len(contracts) == 1 and payslip.struct_id:
            structure_ids = list(set(payslip.struct_id._get_parent_structure().ids))
        else:
            structure_ids = contracts.get_all_structures()
        # get the rules of the structure and thier children
        rule_ids = self.env['hr.payroll.structure'].browse(structure_ids).get_all_rules()
        # run the rules by sequence
        sorted_rule_ids = [id for id, sequence in sorted(rule_ids, key=lambda x: x[1])]
        sorted_rules = self.env['hr.salary.rule'].browse(sorted_rule_ids)

        for contract in contracts:
            employee = contract.employee_id
            localdict = dict(baselocaldict, employee=employee, contract=contract)
            for rule in sorted_rules:
                key = rule.code + '-' + str(contract.id)
                localdict['result'] = None
                localdict['result_qty'] = 1.0
                localdict['result_rate'] = 100
                # check if the rule can be applied
                if rule._satisfy_condition(localdict) and rule.id not in blacklist:
                    # compute the amount of the rule
                    amount, qty, rate = rule._compute_rule(localdict)
                    # check if there is already a rule computed with that code
                    previous_amount = rule.code in localdict and localdict[rule.code] or 0.0
                    # set/overwrite the amount computed for this rule in the localdict
                    tot_rule = amount * qty * rate / 100.0
                    localdict[rule.code] = tot_rule
                    rules_dict[rule.code] = rule
                    # sum the amount for its salary category
                    localdict = _sum_salary_rule_category(localdict, rule.category_id, tot_rule - previous_amount)
                    # create/overwrite the rule in the temporary results
                    result_dict[key] = {
                        'salary_rule_id': rule.id,
                        'contract_id': contract.id,
                        'name': rule.name,
                        'code': rule.code,
                        'category_id': rule.category_id.id,
                        'sequence': rule.sequence,
                        'appears_on_payslip': rule.appears_on_payslip,
                        'condition_select': rule.condition_select,
                        'condition_python': rule.condition_python,
                        'condition_range': rule.condition_range,
                        'condition_range_min': rule.condition_range_min,
                        'condition_range_max': rule.condition_range_max,
                        'amount_select': rule.amount_select,
                        'amount_fix': rule.amount_fix,
                        'amount_python_compute': rule.amount_python_compute,
                        'amount_percentage': rule.amount_percentage,
                        'amount_percentage_base': rule.amount_percentage_base,
                        'register_id': rule.register_id.id,
                        'amount': amount,
                        'employee_id': contract.employee_id.id,
                        'quantity': qty,
                        'rate': rate,
                    }
                else:
                    # blacklist this rule and its children
                    blacklist += [id for id, seq in rule._recursive_search_of_rules()]

        return list(result_dict.values())

    # YTI TODO To rename. This method is not really an onchange, as it is not in any view
    # employee_id and contract_id could be browse records
    def onchange_employee_id(self, date_from, date_to, employee_id=False, contract_id=False):

        # defaults
        res = {
            'value': {
                'line_ids': [],
                # delete old input lines
                'input_line_ids': [(2, x,) for x in self.input_line_ids.ids],
                # delete old worked days lines
                'worked_days_line_ids': [(2, x,) for x in self.worked_days_line_ids.ids],
                # 'details_by_salary_head':[], TODO put me back
                'name': '',
                'contract_id': False,
                'struct_id': False,
            }
        }
        if (not employee_id) or (not date_from) or (not date_to):
            return res
        ttyme = datetime.combine(fields.Date.from_string(date_from), time.min)
        employee = self.env['hr.employee'].browse(employee_id)
        locale = self.env.context.get('lang') or 'en_US'
        res['value'].update({
            'name': _('Salary Slip of %s for %s') % (
            employee.name, tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale))),
            'company_id': employee.company_id.id,
        })

        if not self.env.context.get('contract'):
            # fill with the first contract of the employee
            contract_ids = self.get_contract(employee, date_from, date_to)
        else:
            if contract_id:
                # set the list of contract for which the input have to be filled
                contract_ids = [contract_id]
            else:
                # if we don't give the contract, then the input to fill should be for all current contracts of the employee
                contract_ids = self.get_contract(employee, date_from, date_to)

        if not contract_ids:
            return res
        contract = self.env['hr.contract'].browse(contract_ids[0])
        res['value'].update({
            'contract_id': contract.id
        })
        struct = contract.struct_id
        if not struct:
            return res
        res['value'].update({
            'struct_id': struct.id,
        })
        # computation of the salary input
        contracts = self.env['hr.contract'].browse(contract_ids)
        worked_days_line_ids = self.get_worked_day_lines(contracts, date_from, date_to)
        input_line_ids = self.get_inputs(contracts, date_from, date_to)
        res['value'].update({
            'worked_days_line_ids': worked_days_line_ids,
            'input_line_ids': input_line_ids,
        })
        return res

    @api.onchange('employee_id', 'date_from', 'date_to')
    def onchange_employee(self):
        if (not self.employee_id) or (not self.date_from) or (not self.date_to):
            return

        employee = self.employee_id
        date_from = self.date_from
        date_to = self.date_to
        contract_ids = []

        # ttyme = datetime.fromtimestamp(time.mktime(time.strptime(str(date_from), "%Y-%m-%d")))
        ttyme = datetime.strptime(str(self.date_from), "%Y-%m-%d")
        locale = self.env.context.get('lang') or 'es_PE'
        self.name = _('BOLETA DE PAGO %s DE %s') % (
            employee.name, tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale)).upper())
        self.periodo_pago = tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale)).upper()
        self.company_id = employee.company_id

        if not self.env.context.get('contract') or not self.contract_id:
            contract_ids = self.get_contract(employee, date_from, date_to)
            if not contract_ids:
                return
            self.contract_id = self.env['hr.contract'].browse(contract_ids[0])

        if not self.contract_id.struct_id:
            return
        self.struct_id = self.contract_id.struct_id

    @api.onchange('contract_id')
    def onchange_contract(self):

        if not self.contract_id:
            self.struct_id = False
        self.with_context(contract=True).onchange_employee()
        return

    def get_salary_line_total(self, code):

        self.ensure_one()
        line = self.line_ids.filtered(lambda line: line.code == code)
        if line:
            return line[0].total
        else:
            return 0.0

    # @api.depends('employee_id', 'date_from', 'date_to', 'contract_id')
    # def _compute_leave_days(self):
    #     print('ingresa a compute leave days')
    #     for payslip_id in self:
    #         paid_leave_days = 0
    #         unpaid_leave_days = 0
    #         paid_leave_hours = 0
    #         unpaid_leave_hours = 0
    #
    #         unpaid_leave_ids = self.env['hr.leave']
    #         paid_leave_ids = self.env['hr.leave']
    #
    #         first_contract_date = payslip_id.contract_id.first_contract_date if payslip_id.contract_id.first_contract_date else None
    #
    #         planilla_mes = payslip_id.date_to.month
    #         planilla_ano = payslip_id.date_to.year
    #         cantidad_dias_mes = calendar.monthrange(planilla_ano, planilla_mes)[1]
    #
    #         if first_contract_date and payslip_id.date_from <= first_contract_date <= payslip_id.date_to:
    #             cantidad_posible_total = cantidad_dias_mes - first_contract_date.day + 1
    #             if cantidad_posible_total > 30:
    #                 cantidad_posible_total = 30
    #         else:
    #             if payslip_id.planilla_cese:
    #                 cantidad_posible_total = payslip_id.date_to.day
    #             else:
    #                 cantidad_posible_total = 30
    #
    #         dias_no_trabajados = paid_leave_days + unpaid_leave_days
    #         dias_trabajados = cantidad_posible_total - dias_no_trabajados
    #         dias_enteros_trabajados = cantidad_posible_total - dias_no_trabajados
    #
    #         if dias_trabajados < 0:
    #             dias_trabajados = 0
    #             dias_enteros_trabajados = 0
    #         if dias_no_trabajados == cantidad_dias_mes:
    #             dias_trabajados = 0
    #             dias_enteros_trabajados = 0
    #         if dias_enteros_trabajados < 0:
    #             dias_enteros_trabajados = 0
    #
    #         payslip_id.paid_leave_days = paid_leave_days
    #         payslip_id.unpaid_leave_days = unpaid_leave_days
    #         payslip_id.dias_trabajados = dias_trabajados
    #         payslip_id.dias_enteros_trabajados = dias_enteros_trabajados
    #         payslip_id.sueldo_nominal = payslip_id.contract_id.wage
    #         print(payslip_id.sueldo_nominal)
    #         payslip_id.sueldo_basico_planilla = payslip_id.contract_id.wage / 30 * dias_trabajados

    # @api.depends('employee_id', 'date_from', 'date_to', 'contract_id')
    # def _compute_leave_days(self):
    #     print('ingresa a compute leave days')
    #     for payslip_id in self:
    #         paid_leave_days = 0
    #         unpaid_leave_days = 0
    #         unpaid_leave_hours = 0
    #         paid_leave_hours = 0
    #
    #         unpaid_leave_ids = self.env['hr.leave']
    #         paid_leave_ids = self.env['hr.leave']
    #
    #         first_contract_date = payslip_id.contract_id.first_contract_date if payslip_id.contract_id.first_contract_date else None
    #
    #         planilla_mes = payslip_id.date_to.month
    #         planilla_ano = payslip_id.date_to.year
    #         cantidad_dias_mes = calendar.monthrange(planilla_ano, planilla_mes)[1]
    #
    #         horas_por_dia = 8
    #
    #         if first_contract_date and payslip_id.date_from <= first_contract_date <= payslip_id.date_to:
    #             cantidad_posible_total = cantidad_dias_mes - first_contract_date.day + 1
    #             if cantidad_posible_total > 30:
    #                 cantidad_posible_total = 30
    #         else:
    #             if payslip_id.planilla_cese:
    #                 cantidad_posible_total = payslip_id.date_to.day
    #             else:
    #                 cantidad_posible_total = 30
    #
    #         leave_ids = self.env['hr.leave'].search([
    #             ('employee_id', '=', payslip_id.employee_id.id),
    #             ('date_from', '<=', payslip_id.date_to),
    #             ('date_to', '>=', payslip_id.date_from),
    #             ('state', '=', 'validate')
    #         ])
    #
    #         for leave in leave_ids:
    #             leave_days = leave.number_of_days if leave.number_of_days else 0
    #             leave_hours = leave.number_of_hours_display if leave.number_of_hours_display else 0
    #
    #
    #             if leave.holiday_status_id.request_unit == 'hour':
    #                 leave_hours_to_days = leave_hours / horas_por_dia
    #                 if leave.holiday_status_id.unpaid:
    #                     unpaid_leave_hours += leave_hours
    #                 else:
    #                     paid_leave_hours += leave_hours
    #             else:
    #                 if leave.holiday_status_id.unpaid:
    #                     unpaid_leave_days += leave_days
    #                 else:
    #                     paid_leave_days += leave_days
    #
    #         dias_no_trabajados = (
    #                 paid_leave_days +
    #                 unpaid_leave_days +
    #                 (paid_leave_hours + unpaid_leave_hours) / horas_por_dia
    #         )
    #         dias_trabajados = cantidad_posible_total - dias_no_trabajados
    #         dias_enteros_trabajados = math.ceil(dias_trabajados)
    #
    #         if dias_trabajados < 0:
    #             dias_trabajados = 0
    #             dias_enteros_trabajados = 0
    #         if dias_no_trabajados >= cantidad_dias_mes:
    #             dias_trabajados = 0
    #             dias_enteros_trabajados = 0
    #         if dias_enteros_trabajados < 0:
    #             dias_enteros_trabajados = 0
    #
    #         payslip_id.paid_leave_days = paid_leave_days
    #         payslip_id.unpaid_leave_days = unpaid_leave_days
    #         payslip_id.dias_trabajados = dias_trabajados
    #         payslip_id.dias_enteros_trabajados = dias_enteros_trabajados
    #         payslip_id.sueldo_nominal = payslip_id.contract_id.wage
    #         payslip_id.sueldo_basico_planilla = payslip_id.contract_id.wage / 30 * dias_trabajados
    #
    #         print(f"Días trabajados: {dias_trabajados}, Días no trabajados: {dias_no_trabajados}")
    #         print(
    #             f"Horas no trabajadas (pagadas): {paid_leave_hours}, Horas no trabajadas (no pagadas): {unpaid_leave_hours}")

    # @api.depends('employee_id', 'date_from', 'date_to', 'contract_id')
    # def _compute_leave_days(self):
    #     print('ingresa a compute leave days')
    #     for payslip_id in self:
    #         paid_leave_days = 0
    #         unpaid_leave_days = 0
    #         unpaid_leave_hours = 0
    #         paid_leave_hours = 0
    #
    #         unpaid_leave_ids = self.env['hr.leave']
    #         paid_leave_ids = self.env['hr.leave']
    #
    #         first_contract_date = payslip_id.contract_id.first_contract_date if payslip_id.contract_id.first_contract_date else None
    #
    #         planilla_mes = payslip_id.date_to.month
    #         planilla_ano = payslip_id.date_to.year
    #         cantidad_dias_mes = calendar.monthrange(planilla_ano, planilla_mes)[1]
    #
    #         horas_por_dia = 8  # Jornada laboral diaria
    #
    #         if first_contract_date and payslip_id.date_from <= first_contract_date <= payslip_id.date_to:
    #             cantidad_posible_total = cantidad_dias_mes - first_contract_date.day + 1
    #             if cantidad_posible_total > 30:
    #                 cantidad_posible_total = 30
    #         else:
    #             if payslip_id.planilla_cese:
    #                 cantidad_posible_total = payslip_id.date_to.day
    #             else:
    #                 cantidad_posible_total = 30
    #
    #         leave_ids = self.env['hr.leave'].search([
    #             ('employee_id', '=', payslip_id.employee_id.id),
    #             ('date_from', '<=', payslip_id.date_to),
    #             ('date_to', '>=', payslip_id.date_from),
    #             ('state', '=', 'validate')
    #         ])
    #
    #         for leave in leave_ids:
    #             leave_days = leave.number_of_days if leave.number_of_days else 0
    #             leave_hours = leave.number_of_hours_display if leave.number_of_hours_display else 0
    #
    #             # Manejar ausencias por horas y días
    #             if leave.holiday_status_id.request_unit == 'hour':  # Ausencias por horas
    #                 if leave.holiday_status_id.unpaid:
    #                     unpaid_leave_hours += leave_hours
    #                 else:
    #                     paid_leave_hours += leave_hours
    #             else:  # Ausencias por días
    #                 if leave.holiday_status_id.unpaid:
    #                     unpaid_leave_days += leave_days
    #                 else:
    #                     paid_leave_days += leave_days
    #
    #         # Cálculo de días no trabajados y trabajados
    #         dias_no_trabajados = (
    #                 paid_leave_days +
    #                 unpaid_leave_days +
    #                 (paid_leave_hours + unpaid_leave_hours) / horas_por_dia
    #         )
    #         dias_trabajados = cantidad_posible_total - dias_no_trabajados
    #
    #         # `dias_enteros_trabajados` solo considera ausencias completas por días
    #         dias_enteros_no_trabajados = paid_leave_days + unpaid_leave_days
    #         dias_enteros_trabajados = cantidad_posible_total - dias_enteros_no_trabajados
    #
    #         if dias_trabajados < 0:
    #             dias_trabajados = 0
    #         if dias_enteros_trabajados < 0:
    #             dias_enteros_trabajados = 0
    #
    #         payslip_id.paid_leave_days = paid_leave_days
    #         payslip_id.unpaid_leave_days = unpaid_leave_days
    #         payslip_id.dias_trabajados = dias_trabajados
    #         payslip_id.dias_enteros_trabajados = dias_enteros_trabajados
    #         payslip_id.sueldo_nominal = payslip_id.contract_id.wage
    #         payslip_id.sueldo_basico_planilla = payslip_id.contract_id.wage / 30 * dias_trabajados
    #
    #         print(f"Días trabajados: {dias_trabajados}, Días enteros trabajados: {dias_enteros_trabajados}")
    #         print(
    #             f"Horas no trabajadas (pagadas): {paid_leave_hours}, Horas no trabajadas (no pagadas): {unpaid_leave_hours}")



    # @api.depends('employee_id', 'date_from', 'date_to', 'contract_id')
    # def _compute_leave_days(self):
    #     print('ingresa a compute leave days')
    #     for payslip_id in self:
    #         paid_leave_days = 0
    #         unpaid_leave_days = 0
    #         unpaid_leave_hours = 0
    #         paid_leave_hours = 0
    #
    #         unpaid_leave_ids = self.env['hr.leave']
    #         paid_leave_ids = self.env['hr.leave']
    #
    #         first_contract_date = payslip_id.contract_id.first_contract_date if payslip_id.contract_id.first_contract_date else None
    #
    #         planilla_mes = payslip_id.date_to.month
    #         planilla_ano = payslip_id.date_to.year
    #         cantidad_dias_mes = calendar.monthrange(planilla_ano, planilla_mes)[1]
    #
    #         date_to = payslip_id.date_to
    #         date_from = payslip_id.date_from
    #
    #         horas_por_dia = 8  # Jornada laboral diaria
    #
    #         if first_contract_date and payslip_id.date_from <= first_contract_date <= payslip_id.date_to:
    #             cantidad_posible_total = cantidad_dias_mes - first_contract_date.day + 1
    #             if cantidad_posible_total > 30:
    #                 cantidad_posible_total = 30
    #         else:
    #             if payslip_id.planilla_cese:
    #                 cantidad_posible_total = payslip_id.date_to.day
    #             else:
    #                 cantidad_posible_total = 30
    #
    #         leave_ids = self.env['hr.leave'].search([
    #             ('employee_id', '=', payslip_id.employee_id.id),
    #             ('date_from', '<=', date_to),
    #             ('date_to', '>=', date_from),
    #             ('state', '=', 'validate')
    #         ])
    #
    #         for leave in leave_ids:
    #             leave_days = leave.number_of_days if leave.number_of_days else 0
    #             leave_hours = leave.number_of_hours_display if leave.number_of_hours_display else 0
    #
    #             # Manejar ausencias por horas y días
    #             if leave.holiday_status_id.request_unit == 'hour':  # Ausencias por horas
    #                 if leave.holiday_status_id.unpaid:
    #                     unpaid_leave_hours += leave_hours
    #                 else:
    #                     paid_leave_hours += leave_hours
    #             else:  # Ausencias por días
    #                 if leave.holiday_status_id.unpaid:
    #                     unpaid_leave_days += leave_days
    #                 else:
    #                     paid_leave_days += leave_days
    #
    #         # Cálculo de días no trabajados y trabajados
    #         dias_no_trabajados = (
    #                 paid_leave_days +
    #                 unpaid_leave_days +
    #                 (paid_leave_hours + unpaid_leave_hours) / horas_por_dia
    #         )
    #         dias_trabajados = cantidad_posible_total - dias_no_trabajados
    #
    #         # dias_enteros_trabajados solo considera ausencias completas por días
    #         dias_enteros_no_trabajados = paid_leave_days + unpaid_leave_days
    #         dias_enteros_trabajados = cantidad_posible_total - dias_enteros_no_trabajados
    #
    #         if dias_trabajados < 0:
    #             dias_trabajados = 0
    #         if dias_enteros_trabajados < 0:
    #             dias_enteros_trabajados = 0
    #
    #         payslip_id.paid_leave_days = paid_leave_days
    #         payslip_id.unpaid_leave_days = unpaid_leave_days
    #         payslip_id.dias_trabajados = dias_trabajados
    #         payslip_id.dias_enteros_trabajados = dias_enteros_trabajados
    #         payslip_id.sueldo_nominal = payslip_id.contract_id.wage
    #         payslip_id.sueldo_basico_planilla = payslip_id.contract_id.wage / 30 * dias_trabajados
    #
    #         print(f"Días trabajados: {dias_trabajados}, Días enteros trabajados: {dias_enteros_trabajados}")
    #         print(
    #             f"Horas no trabajadas (pagadas): {paid_leave_hours}, Horas no trabajadas (no pagadas): {unpaid_leave_hours}")

    # @api.depends('employee_id', 'date_from', 'date_to', 'contract_id')
    # def _compute_leave_days(self):
    #     for payslip_id in self:
    #         paid_leave_days = 0
    #         unpaid_leave_days = 0
    #         unpaid_leave_hours = 0
    #         paid_leave_hours = 0
    #
    #         horas_por_dia = 8  # Jornada laboral diaria
    #
    #         if payslip_id.planilla_cese:
    #             last_payslip = self.env['hr.payslip'].search([
    #                 ('employee_id', '=', payslip_id.employee_id.id),
    #                 ('date_to', '<', payslip_id.date_to)
    #             ], order='date_to desc', limit=1)
    #
    #             if not last_payslip:
    #                 raise UserError('No se encontró un payslip previo validado para este empleado.')
    #
    #             last_date_to = last_payslip.date_to
    #
    #             leave_ids = self.env['hr.leave'].search([
    #                 ('employee_id', '=', payslip_id.employee_id.id),
    #                 ('date_from', '>=', last_date_to),
    #                 ('date_to', '<=', payslip_id.date_to),
    #                 ('state', '=', 'validate')
    #             ])
    #         else:
    #             leave_ids = self.env['hr.leave'].search([
    #                 ('employee_id', '=', payslip_id.employee_id.id),
    #                 ('date_from', '<=', payslip_id.date_to),
    #                 ('date_to', '>=', payslip_id.date_from),
    #                 ('state', '=', 'validate')
    #             ])
    #
    #         for leave in leave_ids:
    #             leave_days = leave.number_of_days if leave.number_of_days else 0
    #             leave_hours = leave.number_of_hours_display if leave.number_of_hours_display else 0
    #
    #             # Manejar ausencias por horas y días
    #             if leave.holiday_status_id.request_unit == 'hour':  # Ausencias por horas
    #                 if leave.holiday_status_id.unpaid:
    #                     unpaid_leave_hours += leave_hours
    #                 else:
    #                     paid_leave_hours += leave_hours
    #             else:  # Ausencias por días
    #                 if leave.holiday_status_id.unpaid:
    #                     unpaid_leave_days += leave_days
    #                 else:
    #                     paid_leave_days += leave_days
    #
    #         # Cálculo de días posibles y días trabajados
    #         dias_posibles = 30
    #         dias_no_trabajados = (
    #                 paid_leave_days +
    #                 unpaid_leave_days +
    #                 (paid_leave_hours + unpaid_leave_hours) / horas_por_dia
    #         )
    #         dias_trabajados = dias_posibles - dias_no_trabajados
    #
    #         if dias_trabajados < 0:
    #             dias_trabajados = 0
    #
    #         # Cálculo de días enteros no trabajados y días enteros trabajados
    #         dias_enteros_no_trabajados = paid_leave_days + unpaid_leave_days
    #         dias_enteros_trabajados = dias_posibles - dias_enteros_no_trabajados
    #
    #         if dias_enteros_trabajados < 0:
    #             dias_enteros_trabajados = 0
    #
    #         # Asignación de valores calculados
    #         payslip_id.paid_leave_days = paid_leave_days
    #         payslip_id.unpaid_leave_days = unpaid_leave_days
    #         payslip_id.dias_trabajados = dias_trabajados
    #         payslip_id.dias_enteros_trabajados = dias_enteros_trabajados
    #         payslip_id.sueldo_nominal = payslip_id.contract_id.wage
    #         payslip_id.sueldo_basico_planilla = payslip_id.contract_id.wage / 30 * dias_trabajados
    #
    #         print(f"Días trabajados: {dias_trabajados}, Días enteros trabajados: {dias_enteros_trabajados}")
    #         print(
    #             f"Horas no trabajadas (pagadas): {paid_leave_hours}, Horas no trabajadas (no pagadas): {unpaid_leave_hours}")

    @api.depends('employee_id', 'date_from', 'date_to', 'contract_id')
    def _compute_leave_days(self):
        for payslip_id in self:
            paid_leave_days = 0
            unpaid_leave_days = 0
            unpaid_leave_hours = 0
            paid_leave_hours = 0

            horas_por_dia = 8  # Jornada laboral diaria

            _logger.info(f"Procesando payslip para el empleado: {payslip_id.employee_id.name} "
                         f"desde {payslip_id.date_from} hasta {payslip_id.date_to}")

            mes_inicio = payslip_id.date_to.replace(day=1)
            print(mes_inicio)
            mes_fin = payslip_id.date_to.replace(
                day=calendar.monthrange(payslip_id.date_to.year, payslip_id.date_to.month)[1])
            print(mes_fin)

            if payslip_id.contract_id.date_start and payslip_id.contract_id.date_start > mes_inicio:
                mes_inicio = payslip_id.contract_id.date_start

            _logger.info(f"Rango corregido: desde {mes_inicio} hasta {mes_fin}")


            if payslip_id.planilla_cese:
                _logger.info("El empleado tiene cese en la planilla, buscando el último payslip...")
                last_payslip = self.env['hr.payslip'].search([
                    ('employee_id', '=', payslip_id.employee_id.id),
                    ('date_to', '<', payslip_id.date_to)
                ], order='date_to desc', limit=1)

                if not last_payslip:
                    _logger.error("No se encontró un payslip previo validado para este empleado.")
                    # raise UserError('No se encontró un payslip previo validado para este empleado.')

                last_date_to = last_payslip.date_to
                _logger.info(f"Último payslip encontrado con fecha hasta: {last_date_to}")

                leave_ids = self.env['hr.leave'].search([
                    ('employee_id', '=', payslip_id.employee_id.id),
                    ('date_from', '>=', mes_inicio),
                    ('date_to', '<=', mes_fin),
                    ('state', '=', 'validate')
                ])
            else:
                leave_ids = self.env['hr.leave'].search([
                    ('employee_id', '=', payslip_id.employee_id.id),
                    ('date_from', '<=', mes_fin),
                    ('date_to', '>=', mes_inicio),
                    ('state', '=', 'validate')
                ])

            _logger.info(f"Se encontraron {len(leave_ids)} registros de ausencia para el empleado.")

            for leave in leave_ids:
                _logger.info(f"Procesando ausencia: {leave.holiday_status_id.name} "
                             f"desde {leave.date_from} hasta {leave.date_to} "
                             f"({leave.number_of_days} días, {leave.number_of_hours_display} horas)")

                leave_days = leave.number_of_days if leave.number_of_days else 0
                leave_hours = leave.number_of_hours_display if leave.number_of_hours_display else 0

                if leave.holiday_status_id.request_unit == 'hour':
                    if leave.holiday_status_id.unpaid:
                        unpaid_leave_hours += leave_hours
                        _logger.info(f"Añadiendo {leave_hours} horas de ausencia no pagadas.")
                    else:
                        paid_leave_hours += leave_hours
                        _logger.info(f"Añadiendo {leave_hours} horas de ausencia pagadas.")
                else:
                    if leave.holiday_status_id.unpaid:
                        unpaid_leave_days += leave_days
                        _logger.info(f"Añadiendo {leave_days} días de ausencia no pagadas.")
                    else:
                        paid_leave_days += leave_days
                        _logger.info(f"Añadiendo {leave_days} días de ausencia pagadas.")

            if payslip_id.planilla_cese:
                dias_posibles = payslip_id.date_to.day
            elif (
                    payslip_id.contract_id.first_contract_date and
                    payslip_id.contract_id.first_contract_date.month == payslip_id.date_to.month and
                    payslip_id.contract_id.first_contract_date.year == payslip_id.date_to.year
            ):
                dias_posibles = 30 - (payslip_id.contract_id.first_contract_date.day - 1)
            else:
                dias_posibles = 30

            dias_no_trabajados = (
                    paid_leave_days +
                    unpaid_leave_days +
                    (paid_leave_hours + unpaid_leave_hours) / horas_por_dia
            )
            dias_trabajados = dias_posibles - dias_no_trabajados

            if dias_trabajados < 0:
                dias_trabajados = 0

            dias_enteros_no_trabajados = paid_leave_days + unpaid_leave_days
            dias_enteros_trabajados = dias_posibles - dias_enteros_no_trabajados

            if dias_enteros_trabajados < 0:
                dias_enteros_trabajados = 0

            _logger.info(f"Resumen de días: trabajados {dias_trabajados}, "
                         f"enteros trabajados {dias_enteros_trabajados}, "
                         f"pagados {paid_leave_days}, no pagados {unpaid_leave_days}")

            payslip_id.paid_leave_days = paid_leave_days
            payslip_id.unpaid_leave_days = unpaid_leave_days
            payslip_id.dias_trabajados = dias_trabajados
            payslip_id.dias_enteros_trabajados = dias_enteros_trabajados
            payslip_id.sueldo_nominal = payslip_id.contract_id.wage
            payslip_id.sueldo_basico_planilla = payslip_id.contract_id.wage / 30 * dias_trabajados

            _logger.info(f"Valores finales para {payslip_id.employee_id.name}: "
                         f"paid_leave_days={paid_leave_days}, unpaid_leave_days={unpaid_leave_days}, "
                         f"dias_trabajados={dias_trabajados}, sueldo_nominal={payslip_id.sueldo_nominal}")

    @api.depends('employee_id', 'date_from', 'date_to')
    def _compute_attendance(self):
        for payslip in self:
            attendance = self.env['hr.attendance'].search([
                ('employee_id', '=', payslip.employee_id.id),
                ('check_in', '>=', payslip.date_from),
                ('check_out', '<=', payslip.date_to)
            ])
            total_days = sum(attendance.mapped('worked_days'))
            total_hours = sum(attendance.mapped('worked_hours'))
            # payslip.attendance_days = total_days
            payslip.attendance_hours = total_hours

    def action_server_confirmar_masivo(self):
        for record in self:
            if record.state != 'done':
                record.action_payslip_done()

    def action_server_borrador_masivo(self):
        self.action_payslip_draft()


class HrPayslipLine(models.Model):
    _name = 'hr.payslip.line'
    _inherit = 'hr.salary.rule'
    _description = 'Payslip Line'
    _order = 'contract_id, sequence'

    slip_id = fields.Many2one('hr.payslip', string='Pay Slip', required=True, ondelete='cascade', help="Payslip")
    salary_rule_id = fields.Many2one('hr.salary.rule', string='Rule', required=True, help="salary rule")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, help="Employee")
    contract_id = fields.Many2one('hr.contract', string='Contract', required=True, index=True, help="Contract")
    rate = fields.Float(string='Rate (%)', digits=dp.get_precision('Payroll Rate'), default=100.0)
    amount = fields.Float(digits=dp.get_precision('Payroll'))
    quantity = fields.Float(digits=dp.get_precision('Payroll'), default=1.0)
    total = fields.Float(compute='_compute_total', string='Total', help="Total", digits=dp.get_precision('Payroll'), store=True)

    @api.depends('quantity', 'amount', 'rate')
    def _compute_total(self):

        for line in self:
            line.total = float(line.quantity) * line.amount * line.rate / 100

    @api.model_create_multi
    def create(self, vals_list):

        for values in vals_list:
            if 'employee_id' not in values or 'contract_id' not in values:
                payslip = self.env['hr.payslip'].browse(values.get('slip_id'))
                values['employee_id'] = values.get('employee_id') or payslip.employee_id.id
                values['contract_id'] = values.get('contract_id') or payslip.contract_id and payslip.contract_id.id
                if not values['contract_id']:
                    raise UserError(_('You must set a contract to create a payslip line.'))
        return super(HrPayslipLine, self).create(vals_list)


class HrPayslipWorkedDays(models.Model):
    _name = 'hr.payslip.worked_days'
    _description = 'Payslip Worked Days'
    _order = 'payslip_id, sequence'

    name = fields.Char(string='Description', required=True)
    payslip_id = fields.Many2one('hr.payslip', string='Pay Slip', required=True, ondelete='cascade', index=True, help="Payslip")
    sequence = fields.Integer(required=True, index=True, default=10, help="Sequence")
    code = fields.Char(required=True, help="The code that can be used in the salary rules")
    number_of_days = fields.Float(string='Number of Days', help="Number of days worked")
    number_of_hours = fields.Float(string='Number of Hours', help="Number of hours worked")
    contract_id = fields.Many2one('hr.contract', string='Contract', required=True,
                                  help="The contract for which applied this input")


class HrPayslipInput(models.Model):
    _name = 'hr.payslip.input'
    _description = 'Payslip Input'
    _order = 'payslip_id, sequence'

    name = fields.Char(string='Description', required=True)
    payslip_id = fields.Many2one('hr.payslip', string='Pay Slip', required=True, ondelete='cascade', help="Payslip", index=True)
    sequence = fields.Integer(required=True, index=True, default=10, help="Sequence")
    code = fields.Char(required=True, help="The code that can be used in the salary rules")
    amount = fields.Float(help="It is used in computation. For e.g. A rule for sales having "
                               "1% commission of basic salary for per product can defined in expression "
                               "like result = inputs.SALEURO.amount * contract.wage*0.01.")
    contract_id = fields.Many2one('hr.contract', string='Contract', required=True,
                                  help="The contract for which applied this input")
    loan_line_id = fields.Many2one('hr.loan.line', string="Cuotas  de Préstamo")
    cts_id = fields.Many2one('cts', string="Registro CTS")



class HrPayslipRun(models.Model):
    _name = 'hr.payslip.run'
    _description = 'Payslip Batches'

    name = fields.Char(required=True, readonly=True, states={'draft': [('readonly', False)]})
    slip_ids = fields.One2many('hr.payslip', 'payslip_run_id', string='Payslips', readonly=True,
                               states={'draft': [('readonly', False)]})
    state = fields.Selection([
        ('draft', 'Draft'),
        ('close', 'Close'),
    ], string='Status', index=True, readonly=True, copy=False, default='draft')
    date_start = fields.Date(string='Date From', required=True, readonly=True, help="start date",
                             states={'draft': [('readonly', False)]},
                             default=lambda self: fields.Date.to_string(date.today().replace(day=1)))
    date_end = fields.Date(string='Date To', required=True, readonly=True, help="End date",
                           states={'draft': [('readonly', False)]},
                           default=lambda self: fields.Date.to_string(
                               (datetime.now() + relativedelta(months=+1, day=1, days=-1)).date()))
    credit_note = fields.Boolean(string='Credit Note', readonly=True,
                                 states={'draft': [('readonly', False)]},
                                 help="If its checked, indicates that all payslips generated from here are refund "
                                      "payslips.")
    filecontent = fields.Binary(string='Archivo')
    ano_mes = fields.Date(
        string="Año/Mes",
        store=True,
    )

    def draft_payslip_run(self):
        return self.write({'state': 'draft'})

    def close_payslip_run(self):
        return self.write({'state': 'close'})

    # def plame_rem(self):
    #     reglas_salariales = self.traer_reglas_salariales()
    #     plame = ""
    #     slip_ids = self.slip_ids
    #     slip_ids |= self.env['hr.payslip'].search([
    #         ('date_from', '=', self.date_end.replace(day=1)),
    #     ])
    #     for payslip_id in slip_ids:
    #         for line in payslip_id.line_ids.filtered(lambda x: x.salary_rule_id.id in reglas_salariales):
    #             plame += "{0:02d}|{1}|{2}|{3}|{3}|\r\n".format(
    #                 int(payslip_id.employee_id.identification_type_id.l10n_pe_vat_code),
    #                 payslip_id.employee_id.identification_id,
    #                 line.salary_rule_id.plame_id.code,
    #                 line.total,
    #             )
    #     output = io.BytesIO(io.StringIO(plame).read().encode('utf8'))
    #     self.filecontent = base64.b64encode(output.read())
    #     filename_field = ('0601{0}{1:02d}{2}'.format(self.date_end.year, self.date_end.month, self.env.company.vat))
    #
    #     if self.filecontent:
    #         return {
    #             'res_model': 'ir.actions.act_url',
    #             'type': 'ir.actions.act_url',
    #             'target': 'new',
    #             'url': (
    #                 'web/content/?model=hr.payslip.run'
    #                 '&id={0}'
    #                 '&filename_field={1}'
    #                 '&field=filecontent'
    #                 '&download=true'
    #                 '&filename={1}.REM'.format(
    #                     self.id,
    #                     filename_field
    #                 )
    #             ),
    #         }
    #     else:
    #         raise UserError('Hubo un error en la descarga')

    def plame_rem(self):
        reglas_salariales = self.traer_reglas_salariales()
        slip_ids = self.slip_ids.filtered(
            lambda s: s.employee_id.categoria_kmc != 'practicante'
        )
        slip_ids |= self.env['hr.payslip'].search([
            ('date_from', '=', self.date_end.replace(day=1)),
            ('employee_id.categoria_kmc', '!=', 'practicante'),
        ])

        plame_lines = []

        for payslip_id in slip_ids:
            for line in payslip_id.line_ids.filtered(lambda x: x.salary_rule_id.id in reglas_salariales):
                plame_lines.append((
                    int(payslip_id.employee_id.identification_type_id.l10n_pe_vat_code),
                    payslip_id.employee_id.identification_id,
                    line.salary_rule_id.plame_id.code,
                    line.total
                ))

        plame_lines.sort(key=lambda x: (x[1], x[2], x[3]))

        plame = "\r\n".join(
            "{0:02d}|{1}|{2}|{3}|{3}|".format(*line) for line in plame_lines
        )

        output = io.BytesIO(plame.encode('utf8'))
        self.filecontent = base64.b64encode(output.read())

        filename_field = '0601{0}{1:02d}{2}'.format(
            self.date_end.year, self.date_end.month, self.env.company.vat
        )

        if self.filecontent:
            return {
                'res_model': 'ir.actions.act_url',
                'type': 'ir.actions.act_url',
                'target': 'new',
                'url': (
                    'web/content/?model=hr.payslip.run'
                    '&id={0}'
                    '&filename_field={1}'
                    '&field=filecontent'
                    '&download=true'
                    '&filename={1}.REM'.format(self.id, filename_field)
                ),
            }
        else:
            raise UserError('Hubo un error en la descarga')

    def plame_jor(self):
        plame = ""
        slip_ids = self.slip_ids.filtered(
            lambda s: s.employee_id.categoria_kmc != 'practicante'
        )
        slip_ids |= self.env['hr.payslip'].search([
            ('date_from', '=', self.date_end.replace(day=1)),
            ('employee_id.categoria_kmc', '!=', 'practicante'),
        ])
        for payslip_id in slip_ids:
            plame += "{0:02d}|{1}|{2}|{3}|{4}|{5}|\r\n".format(
                int(payslip_id.employee_id.identification_type_id.l10n_pe_vat_code),
                payslip_id.employee_id.identification_id,
                int(payslip_id.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_JORHRS')).total),
                int(payslip_id.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_JORMIN')).total),
                int(payslip_id.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_JORHRSE')).total),
                int(payslip_id.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_JORMINE')).total),
            )
        output = io.BytesIO(io.StringIO(plame).read().encode('utf8'))
        self.filecontent = base64.b64encode(output.read())
        filename_field = ('0601{0}{1:02d}{2}'.format(self.date_end.year, self.date_end.month, self.env.company.vat))

        if self.filecontent:
            return {
                'res_model': 'ir.actions.act_url',
                'type': 'ir.actions.act_url',
                'target': 'new',
                'url': (
                    'web/content/?model=hr.payslip.run'
                    '&id={0}'
                    '&filename_field={1}'
                    '&field=filecontent'
                    '&download=true'
                    '&filename={1}.JOR'.format(
                        self.id,
                        filename_field
                    )
                ),
            }
        else:
            raise UserError('Hubo un error en la descarga')

    def afp(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        slip_ids = self.slip_ids
        slip_ids |= self.env['hr.payslip'].search([
            ('date_from', '=', self.date_end.replace(day=1)),
        ])
        slip_ids = slip_ids.filtered(
            lambda o: o.employee_id.sistema_pension == 'afp'
        )

        for num, slip_id in enumerate(slip_ids):
            mes_inicio = slip_id.employee_id.contract_id.first_contract_date.month
            ano_inicio = slip_id.employee_id.contract_id.first_contract_date.year

            mes_planilla = slip_id.date_to.month
            ano_planilla = slip_id.date_to.year

            mes_cese = False
            ano_cese = False
            if not slip_id.employee_id.active:
                if not slip_id.employee_id.departure_date:
                    raise UserError('La fecha de cese es obligatoria para este reporte.  El empleado '
                                    'que ocasionó el error es: {0}'.format(slip_id.employee_id.name))
                mes_cese = slip_id.employee_id.departure_date.month
                ano_cese = slip_id.employee_id.departure_date.year

            remcomp = slip_id.line_ids.filtered(
                lambda o: o.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_REMCOMP')
            ).total

            ws.write(num, 0, '{0}'.format(num + 1))
            ws.write(num, 1, slip_id.employee_id.carnet_afp if slip_id.employee_id.carnet_afp else '')
            ws.write(num, 2, '0')
            ws.write(num, 3, slip_id.employee_id.identification_id if slip_id.employee_id.identification_id else '')
            ws.write(num, 4, slip_id.employee_id.primer_apellido if slip_id.employee_id.primer_apellido else '')
            ws.write(num, 5, slip_id.employee_id.segundo_apellido if slip_id.employee_id.segundo_apellido else '')
            ws.write(num, 6, slip_id.employee_id.nombres if slip_id.employee_id.nombres else '')
            ws.write(num, 7, 'S')
            ws.write(num, 8, 'S' if mes_inicio == mes_planilla and ano_inicio == ano_planilla else 'N')
            ws.write(num, 9, 'S' if not slip_id.employee_id.active and mes_cese == mes_planilla and ano_cese == ano_planilla else 'N')
            ws.write(num, 10, '')
            ws.write(num, 11, remcomp)
            ws.write(num, 12, '0')
            ws.write(num, 13, '0')
            ws.write(num, 14, '0')
            ws.write(num, 15, 'N')

        ws.set_column('A:A', 5)
        ws.set_column('B:B', 16)
        ws.set_column('C:C', 3)
        ws.set_column('D:D', 10)
        ws.set_column('E:G', 25)
        ws.set_column('H:K', 3)
        ws.set_column('L:L', 10)
        ws.set_column('M:P', 3)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = 'AFP'

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=hr.payslip.run'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def traer_reglas_salariales(self):
        return self.env['hr.salary.rule'].search([
            ('plame_id', '!=', False),
        ]).ids

    @api.onchange('ano_mes')
    def _onchange_ano_mes(self):
        for payslip_run in self:
            if payslip_run.ano_mes:
                year = payslip_run.ano_mes.year
                month = payslip_run.ano_mes.month
                last_day = calendar.monthrange(year, month)[1]
                payslip_run.date_start = payslip_run.ano_mes
                payslip_run.date_end = payslip_run.ano_mes.replace(day=last_day)
                ttyme = datetime.fromtimestamp(time.mktime(time.strptime(str(payslip_run.ano_mes), "%Y-%m-%d")))
                locale = self.env.context.get('lang') or 'es_PE'
                payslip_run.name = _('PLANILLA DE PAGO PERIODO %s') % (
                    tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale)).upper())
            else:
                payslip_run.name = False
                payslip_run.date_start = False
                payslip_run.date_end = False

    def generar_pagos(self):
        identification_type_id = self.env['l10n_latam.identification.type'].search([
            ('l10n_pe_vat_code', '=', '1')
        ], limit=1)
        for slip_id in self.slip_ids:
            vat = slip_id.employee_id.identification_id
            if not vat:
                raise UserError('El empleado {0} no tiene configurado el numero de documento'.format(slip_id.employee_id.name))
            partner_id = self.env['res.partner'].search([
                ('vat', '=', vat),
                ('type', '=', 'contact'),
            ])
            if len(partner_id) > 1:
                raise UserError('Existe más de 1 contacto con el número de documento {0}'.format(vat))
            if not partner_id:
                partner_id = self.env['res.partner'].create({
                    'name': slip_id.employee_id.name,
                    'vat': slip_id.employee_id.identification_id,
                    'type': 'contact',
                    'l10n_latam_identification_type_id': slip_id.employee_id.identification_type_id.id if slip_id.employee_id.identification_type_id else identification_type_id.id,
                })
            for bank in slip_id.employee_id.bank_account_ids:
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
            amount = slip_id.line_ids.filtered(lambda x: x.code == 'NET').total
            if amount and amount > 0:
                account_id, tipo_pago = self.get_payroll_account(slip_id.employee_id.renta_sunat)
                bank_account_id = slip_id.employee_id.bank_account_ids.filtered(
                    lambda o:  o.hr_tipo_cuenta == 'AHORRO' and
                               o.hr_tipo_mov == 'SUELDO'
                )
                if len(bank_account_id) > 1:
                    raise UserError('Se encontró más de 1 cuenta tipo de Ahorros tipo Sueldo para el empleado {0}'.format(slip_id.employee_id.name))
                if not bank_account_id:
                    raise UserError('No se encontró una cuenta tipo de Ahorros tipo Sueldo para el empleado {0}'.format(slip_id.employee_id.name))
                partner_bank_id = partner_id.bank_ids.filtered(
                    lambda o: o.acc_number == bank_account_id.acc_number
                )
                if not partner_bank_id:
                    raise UserError('No se encontró una cuenta tipo de Ahorros tipo Sueldo para el contacto {0}'.format(slip_id.employee_id.name))
                journal_id = self.env['account.journal'].search([
                    ('bank_id', '=', partner_bank_id.bank_id.id),
                    ('currency_id.name', '=', 'PEN'),
                ])
                data = {
                    'payment_type': 'outbound',
                    'partner_type': 'supplier',
                    'partner_id': partner_id.id,
                    'amount': amount if amount else 0.0,
                    'date': fields.Date.context_today(self),
                    'nota': slip_id.name,
                    'tipo_pago': tipo_pago,
                    'payslip_id': slip_id.id,
                    'partner_bank_id': partner_bank_id.id,
                    'subtipo_pago': '2Q',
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

    def generar_planillon(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 18,
            'bold': True,
        })
        sub_titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 15,
            'bold': True,
        })
        cabecera_style = wb.add_format({
            'font_color': '#DAEEF3',
            'bg_color': 'black',
            'bold': True,
            'font_size': 13,
            'align': 'center',
            'valign': 'vcenter',
        })
        total_style = wb.add_format({
            'top': 1,
            'bottom': 6,
            'bold': True,
        })

        mes = MESES[self.date_end.month]
        ano = self.date_end.year
        ws.write(0, 0, 'PLANILLA DE REMUNERACIONES', titulo_style)
        ws.write(1, 0, '{0} {1}'.format(mes, ano), sub_titulo_style)

        ws.write(3, 0, 'DNI', cabecera_style)
        ws.write(3, 1, 'APELLIDOS Y NOMBRES', cabecera_style)

        num = 0
        slip_ids = self.slip_ids
        slip_ids |= self.env['hr.payslip'].search([
            ('date_from', '=', self.date_end.replace(day=1)),
        ])
        rule_ids = slip_ids.line_ids.salary_rule_id.sorted(lambda x: x.sequence)
        for num, rule_id in enumerate(rule_ids):
            ws.write(3, 2 + num, rule_id.code, cabecera_style)
        ws.write(3, 2 + num + 1, 'TOTAL', cabecera_style)

        total = [0] * len(rule_ids)
        for num, slip_id in enumerate(slip_ids):
            ws.write(4 + num, 0, slip_id.employee_id.identification_id)
            ws.write(4 + num, 1, slip_id.employee_id.name)
            subtotal = 0
            num2 = 0
            for num2, rule_id in enumerate(rule_ids):
                rule_id = slip_id.line_ids.filtered(lambda x: x.salary_rule_id == rule_id)
                total[num2] += rule_id.total
                if rule_id and rule_id.total:
                    subtotal += rule_id.total
                    ws.write(4 + num, 2 + num2, rule_id.total)
            ws.write(4 + num, 2 + num2 + 1, subtotal)

        ws.write(6 + num, 1, 'TOTAL')
        num3 = 0
        for num3 in range(0, len(total)):
            ws.write(6 + num, 2 + num3, total[num3], total_style)

        ws.write(6 + num, 2 + num3 + 1, sum(total), total_style)

        ws.set_column('A:A', 10)
        ws.set_column('B:B', 35)
        ws.set_column('C:ZZ', 17)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Planillon_{0}_{1}'.format(mes, ano))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=hr.payslip.run'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def exportar_interbank(self):
        txt_cabecera = '{0:40}{1:14}{2:9}{3:36}{4:5}\r\n'.format(
            '0104',
            fields.Datetime.context_timestamp(self, fields.Datetime.now()).strftime('%Y%m%d%H%M%S'),
            '',
            '000003000000000225700000000000000000',
            'MC001',
        )
        txt_detalle = ''
        for slip_id in self.slip_ids:
            total = 0
            salary_rule_id = slip_id.line_ids.filtered(
                lambda o: o.salary_rule_id == self.env.ref('hr_payroll_community.hr_rule_net')
            )
            if salary_rule_id:
                total = salary_rule_id.total
            cuenta = ''
            bank_account_id = slip_id.employee_id.bank_account_ids.filtered(
                lambda o: o.hr_tipo_mov == "SUELDO"
            )
            if len(bank_account_id) > 1:
                raise UserError('El empleado {0} tiene más de una cuenta de tipo SUELDO'.format(
                    slip_id.employee_id.name
                ))
            if bank_account_id:
                cuenta = bank_account_id.acc_number[:13]

            if bank_account_id and "INTERBANK" in bank_account_id.bank_id.name.upper():
                txt_detalle += '{0:2}{1:8}{2:42}{3:2}{4:015d}{5:1}{6:7}{7:13}{8:10}{9:3}{10:8}{11:7}{12:20}{13:20}{14:22}{15:015d}\r\n'.format(
                    '02',
                    slip_id.employee_id.identification_id[:8],
                    '',
                    '01',
                    int(self.my_round(total, 2) * 100),
                    '',
                    '0900201',
                    cuenta,
                    '',
                    'P01',
                    slip_id.employee_id.identification_id[:8],
                    '',
                    slip_id.employee_id.name[:20],
                    slip_id.employee_id.name[20:40],
                    '',
                    0,
                )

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
        total = 0
        txt_detalle = ''
        for slip_id in self.slip_ids:
            cuenta = ''
            bank_account_id = slip_id.employee_id.bank_account_ids.filtered(
                lambda o: o.hr_tipo_mov == "SUELDO"
            )
            if len(bank_account_id) > 1:
                raise UserError('El empleado {0} tiene más de una cuenta de tipo SUELDO'.format(
                    slip_id.employee_id.name
                ))
            if bank_account_id:
                cuenta = bank_account_id.acc_number[:14]

            if bank_account_id and "BANCO DE CREDITO" in bank_account_id.bank_id.name.upper():
                importe = 0
                salary_rule_id = slip_id.line_ids.filtered(
                    lambda o: o.salary_rule_id == self.env.ref('hr_payroll_community.hr_rule_net')
                )
                if salary_rule_id:
                    importe = self.my_round(salary_rule_id.total, 2)
                total += importe

                txt_detalle += ('{0:2}{1:14}{2:6}{3:1}{4:8}{5:7}{6:35}{7:40}{8:23}'
                                '{9:1}{10:8}{11:8}{12:7}{13:1}{14:8}{15:4}{16:4}{17:14}.{18:02d}{19:1}\r\n').format(
                    '2A',
                    cuenta,
                    '',
                    '',
                    slip_id.employee_id.identification_id[:8],
                    '',
                    slip_id.employee_id.name[:35],
                    '',
                    'Referencia Beneficiario',
                    '',
                    slip_id.employee_id.identification_id[:8],
                    '',
                    'Ref Emp',
                    '',
                    slip_id.employee_id.identification_id[:8],
                    '',
                    '0001',
                    int(importe),
                    int(importe % 1 * 100),
                    'S',
                )

        txt_cabecera = '{0:7}{1:8}{2:19}{3:7}{4:9}{5:8}{6:28}{7:12}{8:15}\r\n'.format(
            '1000033',
            fields.Datetime.context_timestamp(self, fields.Datetime.now()).strftime('%Y%m%d'),
            'XC00011931636906002',
            '',
            '000000000',
            self.my_round(total, 2),
            '1ERA QUINCENA',
            '',
            '001393721174462',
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

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)

    def resumen_bancos(self):
        consolidado = {}
        for slip_id in self.slip_ids:
            bank_account_id = slip_id.employee_id.bank_account_ids.filtered(
                lambda o: o.hr_tipo_mov == 'SUELDO' and
                          o.hr_tipo_cuenta == 'AHORRO'
            )
            if len(bank_account_id) > 1:
                raise UserError('El empleado {0} tiene más de una cuenta de tipo SUELDO'.format(
                    slip_id.employee_id.name
                ))

            banco = bank_account_id.bank_id.name.upper() if bank_account_id.bank_id.name else False
            if banco:
                if banco in consolidado:
                    consolidado[banco][slip_id.id] = self.get_data_resumen_banco(slip_id, bank_account_id)
                else:
                    consolidado[banco] = {
                        slip_id.id: self.get_data_resumen_banco(slip_id, bank_account_id)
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
            ws.write(0, 0, 'PLANILLA DE REMUNERACIONES - {0}'.format(record), titulo_style)
            ws.write(0, 4, '{0} - {1}'.format(MESES[self.date_end.month], self.date_end.year), titulo_style)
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
        ws.write(0, 0, 'PLANILLA DE REMUNERACIONES', titulo_style)
        ws.write(0, 3, '{0} - {1}'.format(MESES[self.date_end.month], self.date_end.year), titulo_style)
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
            self.filecontent = base64.b64encode(data)
            filename_field = 'Resumen_bancos'

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=hr.payslip.run'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def aportes_afp(self):
        aporte_habitat = ['HABAOBL', 'HABAOBL1']
        com_prima_habitat = ['HABCVAR', 'HABPSEG', 'HABCVAR1', 'HABPSEG1']
        aporte_integra = ['INTAOBL', 'INTAOBL1']
        com_prima_integra = ['INTCVAR', 'INTPSEG', 'INTCVAR1', 'INTPSEG1']
        aporte_prima = ['PRIAOBL', 'PRIAOBL1']
        com_prima_prima = ['PRICVAR', 'PRIPSEG', 'PRICVAR1', 'PRIPSEG1']
        aporte_profuturo = ['PROAOBL', 'PROAOBL1']
        com_prima_profuturo = ['PROCVAR', 'PROPSEG', 'PROCVAR1', 'PROPSEG1']
        total = {
            'HABITAT': {
                'AFILIADOS': 0,
                'APORTES': 0,
                'COMISIONES': 0,
            },
            'INTEGRA': {
                'AFILIADOS': 0,
                'APORTES': 0,
                'COMISIONES': 0,
            },
            'PRIMA': {
                'AFILIADOS': 0,
                'APORTES': 0,
                'COMISIONES': 0,
            },
            'PROFUTURO': {
                'AFILIADOS': 0,
                'APORTES': 0,
                'COMISIONES': 0,
            },
        }

        primer_dia_fch = self.date_end.replace(day=1)
        ultimo_dia = calendar.monthrange(self.date_end.year, self.date_end.month)[1]
        ultimo_dia_fch = dateutil.parser.parse('{0}-{1:02d}-{2:02d}'.format(
            self.date_end.year,
            self.date_end.month,
            ultimo_dia
        )).date()
        planilla_cese_ids = self.env['hr.payslip'].search([
            ('date_to', '>=', primer_dia_fch),
            ('date_to', '<=', ultimo_dia_fch),
            ('planilla_cese', '=', True),
        ])
        tot_slip = self.slip_ids + planilla_cese_ids

        for slip_id in tot_slip:
            # HABITAT
            aporte_habitat_ids = slip_id.line_ids.filtered(
                    lambda o: o.code in aporte_habitat
            )
            com_prima_habitat_ids = slip_id.line_ids.filtered(
                    lambda o: o.code in com_prima_habitat
            )
            if aporte_habitat_ids or com_prima_habitat_ids:
                tot_aporte_habitat = sum(aporte_habitat_ids.mapped('total'))
                tot_com_habitat = sum(com_prima_habitat_ids.mapped('total'))
                if tot_aporte_habitat or tot_com_habitat:
                    total['HABITAT']['AFILIADOS'] += 1
                    total['HABITAT']['APORTES'] += tot_aporte_habitat
                    total['HABITAT']['COMISIONES'] += tot_com_habitat
                    continue

            # INTEGRA
            aporte_integra_ids = slip_id.line_ids.filtered(
                lambda o: o.code in aporte_integra
            )
            com_prima_integra_ids = slip_id.line_ids.filtered(
                lambda o: o.code in com_prima_integra
            )
            if aporte_integra_ids or com_prima_integra_ids:
                tot_aporte_integra = sum(aporte_integra_ids.mapped('total'))
                tot_com_integra = sum(com_prima_integra_ids.mapped('total'))
                if tot_aporte_integra or tot_com_integra:
                    total['INTEGRA']['AFILIADOS'] += 1
                    total['INTEGRA']['APORTES'] += tot_aporte_integra
                    total['INTEGRA']['COMISIONES'] += tot_com_integra
                    continue

            # PRIMA
            aporte_prima_ids = slip_id.line_ids.filtered(
                lambda o: o.code in aporte_prima
            )
            com_prima_prima_ids = slip_id.line_ids.filtered(
                lambda o: o.code in com_prima_prima
            )
            if aporte_prima_ids or com_prima_prima_ids:
                tot_aporte_prima = sum(aporte_prima_ids.mapped('total'))
                tot_com_prima = sum(com_prima_prima_ids.mapped('total'))
                if tot_aporte_prima or tot_com_prima:
                    total['PRIMA']['AFILIADOS'] += 1
                    total['PRIMA']['APORTES'] += tot_aporte_prima
                    total['PRIMA']['COMISIONES'] += tot_com_prima
                    continue

            # PROFUTURO
            aporte_profuturo_ids = slip_id.line_ids.filtered(
                lambda o: o.code in aporte_profuturo
            )
            com_prima_profuturo_ids = slip_id.line_ids.filtered(
                lambda o: o.code in com_prima_profuturo
            )
            if aporte_profuturo_ids or com_prima_profuturo_ids:
                tot_aporte_profuturo = sum(aporte_profuturo_ids.mapped('total'))
                tot_com_profuturo = sum(com_prima_profuturo_ids.mapped('total'))
                if tot_aporte_profuturo or tot_com_profuturo:
                    total['PROFUTURO']['AFILIADOS'] += 1
                    total['PROFUTURO']['APORTES'] += tot_aporte_profuturo
                    total['PROFUTURO']['COMISIONES'] += tot_com_profuturo
                    continue

        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Aportes AFP')

        titulo_style = wb.add_format({
            'bold': True,
        })
        num_style = wb.add_format({
            'num_format': '#,##0.00',
        })

        ws.write(0, 0, 'AFP', titulo_style)
        ws.write(0, 1, 'N° de Afiliados', titulo_style)
        ws.write(0, 2, 'Fondo de pensiones', titulo_style)
        ws.write(0, 3, 'Retenciones y Retribuciones', titulo_style)

        ws.write(1, 0, 'HABITAT', titulo_style)
        ws.write(1, 1, total['HABITAT']['AFILIADOS'], num_style)
        ws.write(1, 2, total['HABITAT']['APORTES'], num_style)
        ws.write(1, 3, total['HABITAT']['COMISIONES'], num_style)

        ws.write(2, 0, 'INTEGRA', titulo_style)
        ws.write(2, 1, total['INTEGRA']['AFILIADOS'], num_style)
        ws.write(2, 2, total['INTEGRA']['APORTES'], num_style)
        ws.write(2, 3, total['INTEGRA']['COMISIONES'], num_style)

        ws.write(3, 0, 'PRIMA', titulo_style)
        ws.write(3, 1, total['PRIMA']['AFILIADOS'], num_style)
        ws.write(3, 2, total['PRIMA']['APORTES'], num_style)
        ws.write(3, 3, total['PRIMA']['COMISIONES'], num_style)

        ws.write(4, 0, 'PROFUTURO', titulo_style)
        ws.write(4, 1, total['PROFUTURO']['AFILIADOS'], num_style)
        ws.write(4, 2, total['PROFUTURO']['APORTES'], num_style)
        ws.write(4, 3, total['PROFUTURO']['COMISIONES'], num_style)

        ws.set_column('A:B', 13)
        ws.set_column('C:C', 18)
        ws.set_column('D:D', 24)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = 'Aportes AFP'

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=hr.payslip.run'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def get_data_resumen_banco(self, slip_id, bank_account_id):
        importe = 0
        salary_rule_id = slip_id.line_ids.filtered(
            lambda o: o.salary_rule_id == self.env.ref('hr_payroll_community.hr_rule_net')
        )
        if salary_rule_id:
            importe = self.my_round(salary_rule_id.total, 2)
        return {
            'tipo_doc': slip_id.employee_id.identification_type_id.name if slip_id.employee_id.identification_type_id.name else '',
            'num_doc': slip_id.employee_id.identification_id,
            'apellido_pat': slip_id.employee_id.primer_apellido if slip_id.employee_id.primer_apellido else slip_id.employee_id.name,
            'apellido_mat': slip_id.employee_id.segundo_apellido if slip_id.employee_id.segundo_apellido else '',
            'nombres': slip_id.employee_id.nombres if slip_id.employee_id.nombres else '',
            'tipo_cuenta': bank_account_id.hr_tipo_cuenta,
            'tipo_movimiento': bank_account_id.hr_tipo_mov,
            'tipo_moneda': bank_account_id.currency_id.name,
            'num_cuenta': bank_account_id.acc_number,
            'importe': importe,
        }


class ResourceMixin(models.AbstractModel):
    _inherit = "resource.mixin"

    def get_work_days_data(self, from_datetime, to_datetime, compute_leaves=True, calendar=None, domain=None):
        """
            By default the resource calendar is used, but it can be
            changed using the `calendar` argument.

            `domain` is used in order to recognise the leaves to take,
            None means default value ('time_type', '=', 'leave')

            Returns a dict {'days': n, 'hours': h} containing the
            quantity of working time expressed as days and as hours.
        """
        resource = self.resource_id
        calendar = calendar or self.resource_calendar_id

        # naive datetimes are made explicit in UTC
        if not from_datetime.tzinfo:
            from_datetime = from_datetime.replace(tzinfo=utc)
        if not to_datetime.tzinfo:
            to_datetime = to_datetime.replace(tzinfo=utc)

        # total hours per day: retrieve attendances with one extra day margin,
        # in order to compute the total hours on the first and last days
        from_full = from_datetime - timedelta(days=1)
        to_full = to_datetime + timedelta(days=1)
        intervals = calendar._attendance_intervals(from_full, to_full, resource)
        day_total = defaultdict(float)
        for start, stop, meta in intervals:
            day_total[start.date()] += (stop - start).total_seconds() / 3600

        # actual hours per day
        if compute_leaves:
            intervals = calendar._work_intervals(from_datetime, to_datetime, resource, domain)
        else:
            intervals = calendar._attendance_intervals(from_datetime, to_datetime, resource)
        day_hours = defaultdict(float)
        for start, stop, meta in intervals:
            day_hours[start.date()] += (stop - start).total_seconds() / 3600

        # compute number of days as quarters
        days = sum(
            float_utils.round(ROUNDING_FACTOR * day_hours[day] / day_total[day]) / ROUNDING_FACTOR
            for day in day_hours
        )
        return {
            'days': days,
            'hours': sum(day_hours.values()),
        }
