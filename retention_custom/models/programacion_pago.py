# -*- coding: utf-8 -*-

from odoo import api, models, fields
import logging

_logger = logging.getLogger(__name__)


class ProgramacionPago(models.Model):
    _inherit = 'programacion.pago.cabecera'

    nro_constancia_retencion = fields.Char(string='Constancia Retención')