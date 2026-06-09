# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)


class stock_quant(models.Model):
    _inherit = 'stock.quant'

    categ_id = fields.Many2one('product.category', string='Categoria', related="product_id.categ_id")