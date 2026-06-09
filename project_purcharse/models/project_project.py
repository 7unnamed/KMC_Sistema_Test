from odoo import models, fields, api
from odoo.exceptions import RedirectWarning, UserError


class ProjectProject(models.Model):
    _name = 'project.project'
    _inherit = ['project.project', 'mail.activity.mixin']

    """Formulario"""   
    prj_presupuesto = fields.Float('COTIZACIÓN AL CLIENTE:', store=True, compute="_genera_totales")
    prj_presupuesto_adicional = fields.Float('PRESUPUESTO ADICIONAL:', store=True, compute="_genera_totales")
    prj_marge = fields.Float('RENTABILIDAD ESPERADA %:', store=True, compute="_genera_totales")
    prj_total = fields.Float('UTILIDAD ESPERADA', store=True, compute="_genera_totales")
    prj_margen_monto = fields.Float('MARGEN MONTO', store=True, compute="_genera_totales")
    moneda = fields.Many2one('res.currency', 'Moneda')
    rate_pe = fields.Float(string='Tipo de Cambio', related="moneda.rate_pe")

    """Reporte"""
    prj_margen_esperada = fields.Float('RENTABILIDAD ESPERADA %:')
    prj_utilidad_esperada = fields.Float('UTILIDAD ESPERADA' )
    prj_costo_esperado_proyectados = fields.Float('COSTOS ESPERADOS O PROYECTADOS', store=True, compute="_genera_totales")
    prj_ppto_costo_base = fields.Float('PPTO COSTO BASE')
    ids_project_line = fields.One2many('project.line', 'ids_project')

    @api.depends('ids_project_line.presupuesto',
                  'ids_project_line.presupuesto_adicional',
                  'ids_project_line.total_ppto',
                  'ids_project_line.margen_esperado',
                  'ids_project_line.margen_monto'
                  )
    def _genera_totales(self):
       try:
                for project in self:
                    _registros = 0
                    _ppto = 0
                    _ppto_adicional = 0
                    _total_costo = 0
                    _total_margen = 0
                    _total_margen_monto = 0
                    _total = 0
                    for line in project.ids_project_line:
                        _registros += 1
                        _ppto += float(line.presupuesto) or 0.0
                        _ppto_adicional += float(line.presupuesto_adicional) or 0.0
                        _total_costo += float(line.total_ppto) or 0.0
                        _total_margen += float(line.margen_esperado) or 0.0
                        _total_margen_monto += float(line.margen_monto) or 0.0
                        _total += float(line.total) or 0.0
                    project.prj_presupuesto = _ppto
                    project.prj_presupuesto_adicional = _ppto_adicional
                    if _ppto > 0:
                        project.prj_marge= ((_ppto - _total)/_ppto)*100
                    else: 
                        project.prj_marge = 0
                    project.prj_margen_monto = _total_margen_monto
                    project.prj_total= _total

       except Exception as e:
           raise UserError("Consulta con Administrador Error al Generar Totales: " + str(e)) 
