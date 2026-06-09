# -*- coding: utf-8 -*-

import dateutil.parser

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models


class HrPeriodoVacacional(models.Model):
    _name = 'hr.periodo.vacacional'
    _description = 'Periodo vacacional'
    _order = 'fecha_inicio desc'

    def _default_ano(self):
        ano_actual = fields.Datetime.now().year
        ano_id = self.env['ano'].search([
            ('name', '=', str(ano_actual))
        ])
        if not ano_id:
            for x in range(-1, 2):
                ano = str(ano_actual + x)
                nuevo_ano_id = self.env['ano'].search([
                    ('name', '=', ano)
                ])
                if not nuevo_ano_id:
                    nuevo_ano_id = self.env['ano'].create({
                        'name': ano,
                    })
                    if not ano_id and ano_actual == int(ano):
                        ano_id = nuevo_ano_id
        return ano_id

    # contract_id = fields.Many2one(
    #     comodel_name='hr.contract',
    #     string='Contratos',
    # )
    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )
    fecha_inicio = fields.Date(string='Fecha inicio')
    fecha_fin = fields.Date(string='Fecha termino')
    name = fields.Char(string='Periodo')
    ganados = fields.Integer(string='Dias ganados')
    gozados = fields.Integer(string='Dias gozados')
    disponibles = fields.Integer(string='Dias disponibles')
    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Empleado',
        # related='contract_id.employee_id',
        # store=True,
    )
    leave_ids = fields.Many2many(
        comodel_name='hr.leave',
        string='Vacaciones',
    )

    @api.onchange('ano_id')
    def _onchange_ano_id(self):
        if self.ano_id:
            self.fecha_inicio = dateutil.parser.parse('{0}-{1}-{2}'.format(
                self.ano_id.name,
                self.employee_id.first_contract_date.month,
                self.employee_id.first_contract_date.day,
            )).date()
            self.fecha_fin = dateutil.parser.parse('{0}-{1}-{2}'.format(
                self.ano_id.name,
                self.employee_id.first_contract_date.month,
                self.employee_id.first_contract_date.day,
            )).date() + relativedelta(years=1, days=-1)
            self.name = 'Periodo {6}: Del {0:02d}/{1:02d}/{2} al {3:02d}/{4:02d}/{5}'.format(
                self.fecha_inicio.day,
                self.fecha_inicio.month,
                self.fecha_inicio.year,
                self.fecha_fin.day,
                self.fecha_fin.month,
                self.fecha_fin.year,
                self.ano_id.name,
            )
            self.calcular_dias()

    def calcular_dias(self):
        for record in self:
            if record.fecha_inicio and record.fecha_fin and record.employee_id:
                if record.fecha_fin <= fields.Date.today():
                    if record.fecha_inicio >= record.employee_id.first_contract_date:
                        ganados = 30
                    else:
                        ganados = 0
                else:
                    r = relativedelta(fields.Date.today(), record.fecha_inicio)
                    ganados = (r.months + (12 * r.years)) * 2.5
                gozados = sum(record.leave_ids.mapped('number_of_days'))
                record.ganados = ganados
                record.gozados = gozados
                record.disponibles = ganados - gozados

    def _cron_calcular_dias(self):
        ano_actual = fields.Datetime.now().year
        ano_ids = self.env['ano'].search([]).filtered(lambda x: int(x.name) >= ano_actual - 2)
        self.search([
            ('ano_id', 'in', ano_ids.ids),
        ]).calcular_dias()
