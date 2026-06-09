# -*- coding: utf-8 -*-

from odoo import models, api, fields


class PayslipOverTime(models.Model):
    _inherit = 'hr.payslip'

    currency_id = fields.Many2one("res.currency", related="company_id.currency_id", string="Moneda",readonly=True, store=True)
    overtime_ids = fields.Many2many('hr.overtime')
    tasa_25  = fields.Float(string='Hrs.25%', compute="_get_inputs")
    tasa_35  = fields.Float(string='Hrs.35%' , compute="_get_inputs")
    total_horas_extras  = fields.Float(string='Total Hras Extras', compute="_get_inputs")
    tasa_100  = fields.Float(string='Hrs.Extra 100%', compute="_get_inputs")   
             
    hora_25 = fields.Float(string='Hrs.Extra 25%', compute="_get_inputs") 
    hora_35 = fields.Float(string='Hrs.Extra 35%', compute="_get_inputs") 
    hora_100 = fields.Float(string='Hrs.Extra 100%', compute="_get_inputs") 


    bonificaciones_extras  = fields.Float(string='Bono Extras', compute="_get_inputs")

    mes_numero = fields.Integer(string='Número de Mes', compute='_compute_mes_numero', store=True)

    @api.depends('date_from')
    def _compute_mes_numero(self):
        for payslip in self:
            payslip.mes_numero = payslip.date_from.month

    @api.depends('employee_id','date_from', 'date_to')
    def _get_inputs(self):
        contract = self.contract_id
        if self.date_from  <= self.date_to :
            overtime_id = self.env['hr.overtime'].search([('employee_id', '=', self.employee_id.id),
                                                        ('contract_id', '=', self.contract_id.id),
                                                        ('state', '=', 'approved'),('date_from', '>=', self.date_from),('date_to', '<=', self.date_to)])
            _tasa_25 = 0
            _tasa_35 = 0
            _tasa_100 = 0
            _bonificaciones_extras = 0
            _total_horas_extras = 0

            _hora_25 = 0
            _hora_35 = 0
            _hora_100 = 0

            for e in overtime_id:
                _tasa_25 += e.tasa_25
                _tasa_35 += e.tasa_35
                _tasa_100 += e.tasa_100

                _hora_25 += e.hrs_25
                _hora_35 += e.hrs_35
                _hora_100 += e.hrs_100

                _bonificaciones_extras += e.importe_bonifaciones

            self.tasa_25 = _tasa_25
            self.tasa_35 = _tasa_35
            self.tasa_100 = _tasa_100

            self.hora_25 = _hora_25
            self.hora_35 = _hora_35
            self.hora_100 = _hora_100

            self.bonificaciones_extras = _bonificaciones_extras
            self.total_horas_extras = self.tasa_25 + self.tasa_35