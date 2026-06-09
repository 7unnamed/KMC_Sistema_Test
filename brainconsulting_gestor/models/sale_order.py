from odoo import models, fields,api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    gestor_documentario_id = fields.Many2one(
        'res.users',
        string='Gestor Documentario',
        default=lambda self: self.partner_id.gestor_documentario_id
    )

    @api.onchange('partner_id')
    def _onchange_partner_id_set_gestor(self):
        for record in self:
            record.gestor_documentario_id = record.partner_id.gestor_documentario_id

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        invoice_vals['gestor_documentario_id'] = self.gestor_documentario_id.id
        return invoice_vals

    @api.model
    def create(self, vals):
        if not vals.get('gestor_documentario_id') and vals.get('partner_id'):
            partner = self.env['res.partner'].browse(vals['partner_id'])
            vals[
                'gestor_documentario_id'] = partner.gestor_documentario_id.id if partner.gestor_documentario_id else False
        return super().create(vals)

