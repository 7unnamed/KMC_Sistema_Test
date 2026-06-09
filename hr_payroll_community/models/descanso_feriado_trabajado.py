# -*- coding: utf-8 -*-

from odoo import api, models, fields


class DescansoFeriadoTrabajado(models.Model):
    _name = "descanso.feriado.trabajado"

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

    name = fields.Char(
        string='Adelanto',
        default='/',
    )
    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Colaborador',
    )
    date_id = fields.Many2one(
        comodel_name='feriado',
        string='Fecha',
    )
    periodo = fields.Selection([
        ('primera_quincena', 'Primera quincena'),
        ('segunda_quincena', 'Segunda quincena'),
    ], string='Periodo')
    tipo = fields.Selection([
        ('descanso', 'Descanso'),
        ('feriado', 'Feriado'),
    ], string='Tipo')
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
        ('done', 'Confirmado'),
    ], string='Estado', default='draft', copy=False)
    total = fields.Monetary(string='Total')
    reason = fields.Text(string='Motivo')
    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )

    qty_horas = fields.Float(string='Cantidad de horas')

    @api.onchange('date_id')
    def _onchange_date(self):
        if self.date_id:
            if self.date_id.fecha.day <= 15:
                self.periodo = 'primera_quincena'
            else:
                self.periodo = 'segunda_quincena'
            self.tipo = self.date_id.tipo

    def validar(self):
        self.state = 'done'
        self.name = self.env['ir.sequence'].next_by_code('descanso.feriado.trabajado')
