from odoo import models, fields, api


class ConceptosPagosTesoreria(models.Model):
    _name = 'conceptos.pagos.tesoreria'
    _description = 'Conceptos de Pagos de Tesorería'
    _order = 'nombre_concepto'
    _rec_name="nombre_concepto"

    nombre_concepto = fields.Char(string='Nombre del Concepto')
    tipo_concepto = fields.Selection([
        ('outbound', 'Enviar Dinero'),
        ('inbound', 'Recibir Dinero')
    ], string='Tipo de Concepto')


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    concepto_pago_id = fields.Many2one(
        'conceptos.pagos.tesoreria', string='Concepto de Pago', domain="[('tipo_concepto', '=', payment_type)]")


    @api.onchange('concepto_pago_id')
    def _onchange_concepto_pago_id(self):
        if self.concepto_pago_id:
            self.ref = self.concepto_pago_id.nombre_concepto


