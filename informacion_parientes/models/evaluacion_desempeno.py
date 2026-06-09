# -*- coding: utf-8 -*-

from odoo import models, fields, api


class EvaluacionDesempeno(models.Model):
    _name = 'evaluacion.desempeno'

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Empleado',
    )
    fecha = fields.Date(string='Fecha')
    productivo = fields.Integer(string='Productivo')
    responsabilidad = fields.Integer(string='Responsabilidad')
    atencion_costos = fields.Integer(string='Atención a los costos')
    atencion_cliente = fields.Integer(string='Atención al cliente')
    presentacion_personal = fields.Integer(string='Presentación personal')
    cooperacion = fields.Integer(string='Cooperación')
    integridad_confianza = fields.Integer(string='Integridad y confianza')
    relaciones_interpersonales = fields.Integer(string='Relaciones interpersonales')
    creatividad_innovacion = fields.Integer(string='Creatividad e innovación')
    interes_desarrollo = fields.Integer(string='Interés por su desarrollo')
    total = fields.Integer(string='Total')

    @api.onchange('productivo', 'responsabilidad', 'atencion_costos', 'atencion_cliente', 'presentacion_personal', 'cooperacion', 'integridad_confianza', 'relaciones_interpersonales', 'creatividad_innovacion', 'interes_desarrollo')
    def _onchange_total(self):
        self.total = self.productivo + self.responsabilidad + self.atencion_costos + self.atencion_cliente + self.presentacion_personal + self.cooperacion + self.integridad_confianza + self.relaciones_interpersonales + self.creatividad_innovacion + self.interes_desarrollo