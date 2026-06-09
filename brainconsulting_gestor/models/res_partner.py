from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    gestor_documentario_id = fields.Many2one(
        'res.users',
        string='Gestor Documentario'
    )
