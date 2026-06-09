from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class AccountMove(models.Model):
    _inherit = "account.move"

 
    monto_retencion = fields.Float(string="Retencion", store=True)
    tipo_retencion = fields.Many2one('l10n_pe_edi.catalog.23', string='Sujetos a Retencion')
    porcentaje_retencion = fields.Float(string='Retencion (%):',store=True, related="tipo_retencion.rate")


    @api.onchange('tipo_retencion')
    def _calcula_retencion(self):
        for rec in self:
            type_list = ['out_invoice']
            if rec.porcentaje_retencion > 0 and rec.move_type in type_list:
                _total=rec.amount_total
                rec.monto_retencion = round(( _total* rec.porcentaje_retencion) / 100)


