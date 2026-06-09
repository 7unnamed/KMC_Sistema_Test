# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
import datetime
import pytz


class Cuadro_HrRenta5Cat(models.Model):
    _name = 'renta.quinta.cuadro'
    _description = "Cuadro Renta Anual"
    _inherit = ['mail.thread']

    year = fields.Selection('_get_year_options', string='Año', required=True)
    tramo = fields.Integer('Tramo', required=True)
    rango_desde = fields.Float('Rango Desde')
    rango_hasta = fields.Float('Rango Hasta')
    porcentaje = fields.Float('Porcentaje', digits=(16, 3))

    # Restricción de unicidad para el campo "año" y "tramo"
    _sql_constraints = [
        ('unique_año_tramo', 'unique(year, tramo)', 'El año y el tramo deben ser únicos.')
    ]

    @staticmethod
    def _get_year_options():
        current_year = datetime.datetime.now().year
        year_range = range(current_year - 40, current_year + 40)  # Obtén los años de 40 años anteriores y posteriores al año actual
        return [(str(year), str(year)) for year in year_range]
