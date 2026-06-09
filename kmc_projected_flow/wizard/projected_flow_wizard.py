from odoo import models, fields, api

class ProjectedFlowWizard(models.TransientModel):
    _name = 'projected.flow.wizard'
    _description = 'Asistente de Reporte de Flujo de Caja'

    start_date = fields.Date(string='Fecha de inicio', required=True)
    end_date = fields.Date(string='Fecha de fin', required=True)

    def generate_report(self):
        return True  # Implementación futura