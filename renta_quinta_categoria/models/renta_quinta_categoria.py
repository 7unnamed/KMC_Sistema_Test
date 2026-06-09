# -*- coding: utf-8 -*-

from odoo import fields, models, api


class RentaQuintaCategoria(models.Model):
    _name = 'renta.quinta.categoria'
    _description = 'Renta de Quinta Categoría'

    empleado = fields.Many2one('hr.employee', string='Empleado')
    concepto = fields.Char(string='Concepto') 
    year = fields.Char(string='Año')
    enero = fields.Float(string='Enero')
    febrero = fields.Float(string='Febrero')
    marzo = fields.Float(string='Marzo')
    abril = fields.Float(string='Abril')
    mayo = fields.Float(string='Mayo')
    junio = fields.Float(string='Junio')
    julio = fields.Float(string='Julio')
    agosto = fields.Float(string='Agosto')
    setiembre = fields.Float(string='Setiembre')
    octubre = fields.Float(string='Octubre')
    noviembre = fields.Float(string='Noviembre')
    diciembre = fields.Float(string='Diciembre')
    totales = fields.Float(string='Totales', compute='_compute_totales', store=True)
    # sueldo_variado = fields.Boolean(string='Sueldo Variado', compute='_compute_sueldo_variado', store=True)
    # mes_variacion = fields.Integer(string='Mes de Variación', compute='_compute_mes_variacion', store=True)

    @api.depends('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'setiembre', 'octubre', 'noviembre', 'diciembre')
    def _compute_totales(self):
        for rec in self:
            rec.totales = rec.enero + rec.febrero + rec.marzo + rec.abril + rec.mayo + rec.junio + rec.julio + rec.agosto + rec.setiembre + rec.octubre + rec.noviembre + rec.diciembre

