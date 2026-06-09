# -*- coding: utf-8 -*-
from odoo import models, fields, api

class ResPartner(models.Model):
    _inherit = 'res.partner'


    @api.onchange('state_id', 'city_id', 'l10n_pe_district')
    def _compute_zip(self):
        for record in self:
            if record.state_id and record.city_id and record.l10n_pe_district:
                ubigeo = self.env['ubigeo.partner'].search([
                    ('state_id', '=', record.state_id.id),
                    ('city_id', '=', record.city_id.id),
                    ('l10n_pe_district', '=', record.l10n_pe_district.id)
                ], limit=1)
                record.zip = ubigeo.zip if ubigeo else ''