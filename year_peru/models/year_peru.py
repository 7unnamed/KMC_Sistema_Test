from odoo import models, fields
import datetime

class AnioPeruano(models.Model):
    _name = 'year.peru'
    _description = 'Año Peruano'
    _order = 'year desc'
    

    year = fields.Selection('_get_year_options', string='Año', required=True)
    uit = fields.Float(string='UIT')
    name = fields.Char(string='Nombre')

    # Restricción de unicidad para el campo "año" 
    _sql_constraints = [
        ('unique_año', 'unique(year)', 'El año debe ser únicos.')
    ]

    @staticmethod
    def _get_year_options():
        current_year = datetime.datetime.now().year
        year_range = range(current_year - 40, current_year + 40)  # Obtén los años de 40 años anteriores y posteriores al año actual
        return [(str(year), str(year)) for year in year_range]