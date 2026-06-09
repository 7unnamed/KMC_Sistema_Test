# -/- coding: utf-8 -/-
from odoo import models, fields, api, tools
from odoo.exceptions import ValidationError


class project_line(models.Model):
    _name = 'project.line'
    _description = 'Detalle proyecto'
    """One2Many"""
    ids_project = fields.Many2one('project.project')
    """Details"""
    partida = fields.Many2one('account.budget.post','Codigo',required=True)
    nombre_partida = fields.Char(related='partida.name',string='Nombre Partida')
    """Reporte-Ingresos"""
    presupuesto = fields.Float('Presupuesto', required=True )
    presupuesto_soles = fields.Float('Presupuesto S/.' )
    presupuesto_adicional = fields.Float('Ppto Adicional')
    presupuesto_adicional_soles = fields.Float('Ppto Adicional S/.' )
    margen_esperado  = fields.Float('Margen por Partida esperado %' )
    margen_monto = fields.Float('Margen Monto')
    margen_costo = fields.Float('Margen Costo')
    total = fields.Float('Total')
    total_ppto  = fields.Float('Total Presupuesto')
    observacion = fields.Char('Observaciones')
    account_analytic_id = fields.Many2one("account.analytic.account", string="Centro de Costo", store=True, compute="_compute_analytic_account")
 
    _sql_constraints = [
        ('items_unique', 'unique(ids_project, partida)', 'Detalle del Presupuesto Repetido')]

    """Calculos RG """
    @api.onchange('ids_project.rate_pe','presupuesto', 'presupuesto_adicional','margen_esperado')
    def _calcula_linea_total(self):
        _total_ppto = 0.00
        for line in self:
         _total_ppto =float (line.presupuesto + line.presupuesto_adicional) 
         _tc = line.ids_project.rate_pe
         line.presupuesto_soles = line.presupuesto * _tc
         line.presupuesto_adicional_soles = line.presupuesto_adicional * _tc
         line.margen_monto = float(_total_ppto * (line.margen_esperado / 100))

         # Cálculo de Marge Costo: (margen_monto * 100) / ((presupuesto + adicional) - margen)
         if (_total_ppto - line.margen_monto) != 0:
             line.marge_costo = (line.margen_monto * 100) / (_total_ppto - line.margen_monto)
         else:
             line.marge_costo = 0  # Evita división por cero

         line.total = ((100 - line.marge_costo) * float(line.presupuesto_soles))/100
         line.total_ppto = _total_ppto
 

    @api.depends("ids_project.analytic_account_id")
    def _compute_analytic_account(self):
        for rec in self:
            account = rec.mapped("ids_project.analytic_account_id")
            if len(account) == 1:
                rec.account_analytic_id = account
            else:
                rec.account_analytic_id = False