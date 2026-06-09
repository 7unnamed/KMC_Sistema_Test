from odoo import models, fields, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    gestor_documentario_id = fields.Many2one(
        'res.users',
        string='Gestor Documentario',
        default=lambda self: self.partner_id.gestor_documentario_id
    )

    @api.onchange('partner_id')
    def _onchange_partner_id_set_gestor(self):
        for record in self:
            if record.partner_id:
                record.gestor_documentario_id = record.partner_id.gestor_documentario_id

