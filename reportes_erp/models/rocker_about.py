# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
import logging


_logger = logging.getLogger(__name__)


class rocker_about(models.TransientModel):
    _name = "rocker.about"
    _description = "Rocker About box"

    name = fields.Html(string="Name", readonly=True, default="<H2>Rocker Reporting</H2")
    paypal = fields.Html(string="PauPal", readonly=True, default='')
    legal = fields.Html(string="Legal", readonly=True, default='')

    @api.model
    def _show_about(self):
        _logger.debug('Open About ')
        context = {}
        context['message'] = "Rocker Reporting is nice"
        title = 'About Rocker Reporting'
        view = self.env.ref('reportes_erp.rocker_about')
        view_id = self.env.ref('reportes_erp.rocker_about').id
        return {
            'name': title,
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'rocker.about',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'context': context,
        }
        # return
