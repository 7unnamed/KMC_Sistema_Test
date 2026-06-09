from odoo import models, fields

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    renta_quinta_rem_acumulada_otra_empresa = fields.Float('Renta Acumulada Otra Empresa')
    renta_quinta_retencion_acumulada_otra_empresa = fields.Float('5ta Acumulada Otra Empresa')
    renta_quinta_periodo_inicio = fields.Date('Periodo Inicio Otra Empresa')
    renta_quinta_periodo_fin = fields.Date('Periodo Fin Otra Empresa')