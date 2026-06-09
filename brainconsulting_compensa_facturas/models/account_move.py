# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

import logging

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_open_wizard_compensacion(self):
        self.ensure_one()
        return {
            'name': 'Compensar Facturas',
            'type': 'ir.actions.act_window',
            'res_model': 'compensacion.factura.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_factura_cliente_id': self.id,
                'default_partner_id': self.partner_id.id,
            }
        }