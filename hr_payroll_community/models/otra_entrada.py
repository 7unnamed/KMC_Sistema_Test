# -*- coding: utf-8 -*-

from odoo import models, fields, api


class OtraEntrada(models.Model):
    _name = 'otra.entrada'

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Empleado',
    )
    name = fields.Char(string='Concepto')
    concepto = fields.Many2one('hr.salary.rule',string='Concepto')
    code = fields.Char(string='Código')
    fch_inicio = fields.Date(string='Fecha Inicio')
    fch_fin = fields.Date(string='Fecha Fin')
    amount = fields.Float(string='Monto')

    @api.onchange('concepto')
    def _onchange_concepto(self):
        if self.concepto:
            self.name = self.concepto.name
            self.code = self.concepto.code
        else:
            self.name = False
            self.code = False

    @api.model
    def create(self, vals):
        if vals.get('concepto'):
            concepto = self.env['hr.salary.rule'].browse(vals['concepto'])
            vals['name'] = concepto.name
            vals['code'] = concepto.code
        return super().create(vals)

    def write(self, vals):
        if vals.get('concepto'):
            concepto = self.env['hr.salary.rule'].browse(vals['concepto'])
            vals['name'] = concepto.name
            vals['code'] = concepto.code
        return super().write(vals)
