# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    categoria_escala_salarial_id = fields.Many2one(
        comodel_name='categoria.escala.salarial',
        string='Categoría Escala Salarial',
    )
    ubicacion = fields.Selection(selection=[
        ('almacen', 'Almacén KMC'),
        ('ofcina', 'Oficina KMC'),
    ], string='Ubicación')
    escala_variable = fields.Many2one(
        comodel_name='escala.variable',
        string='Escala Variable'
    )
    retjudp = fields.Boolean(string='Retención judicial porcentaje')
    retjudm = fields.Boolean(string='Retención Judicial monto')
    retjudp_monto = fields.Float(string='Porcentaje retención judicial')
    retjudm_monto = fields.Float(string='Monto retención judicial')
    bono_movilidad = fields.Float(string='Movilidad S/.')
    categoria_kmc = fields.Selection(selection=[
        ('empleado', 'Empleado'),
        ('empleado_fijo', 'Empleado fijo'),
        ('empleado_variable', 'Empleado variable'),
        ('practicante', 'Practicante'),
        ('ejecutivo', 'Ejecutivo'),
        ('obrero', 'Obrero'),
        ('portuario', 'Trabajador portuario o panificado'),
    ], string='Categoría', default='empleado')
    ocupacion_sunat = fields.Char(string='Ocupación SUNAT')
    nsfi = fields.Char(string='NSFI')
    bono_regular = fields.Float(string='Bono regular S/.')
    special_5ta_calculation = fields.Boolean(string='Cálculo Especial de 5ta')
    apply_rem_variable_casuistica = fields.Boolean(
        string="Casuística Rem. Variable (5ta)",
        help="Si está activo, las reglas de 5ta aplican la casuística especial para este empleado."
    )
