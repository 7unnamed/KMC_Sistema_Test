# -*- coding: utf-8 -*-

import requests
import json

from odoo import fields, models, api
from odoo.exceptions import UserError


class ProductProduct(models.Model):
    _inherit = "product.product"

    def actualizar_precio_cantidad_riqra(self):
        if not self.riqra_id:
            raise UserError('No se ha encontrado el ID de Riqra para el producto: {0}'.format(self.name))
        company_id = self.env['res.company'].search([
            ('vat', '=', 20516804484)
        ])
        api_key = company_id.riqra_key
        url = '{0}products/{1}'.format(company_id.riqra_url, self.riqra_id)
        pricelist_id = self.env['product.pricelist'].search([
            ('name', '=', 'DETALLISTA')
        ])
        if not pricelist_id:
            raise UserError('No se encontró la lista de precios DETALLISTA')
        product_id = self.env['product.product'].search([
            ('product_tmpl_id', '=', self.id)
        ], limit=1)
        price = pricelist_id.get_product_price(product_id, 1, False)
        payload = json.dumps({
            "mainVariant": {
                "stock": self.qty_available,
                "price": price,
            }
        })
        headers = {
            'api-key': api_key,
            'Content-Type': 'application/json'
        }
        response = requests.request("PATCH", url, headers=headers, data=payload)

    def crear_riqra(self):
        company_id = self.env['res.company'].search([
            ('vat', '=', 20516804484)
        ])
        api_key = company_id.riqra_key
        url = '{0}products'.format(company_id.riqra_url)
        subcategorias = self.obtener_subcategorias()

        payload = json.dumps({
            "name": self.name,
            "mainVariant": {
                "sku": self.cod_kmc,
                "price": self.list_price,
                "stock": self.qty_available,
            },
            "subcategories": [subcategorias[0]],
        })
        # TODO: COLOCAR URL Y API KEY EN UNA VARIABLE DE CONFIGURACIÓN
        headers = {
            'api-key': api_key,
            'Content-Type': 'application/json'
        }
        response = requests.request("POST", url, headers=headers, data=payload)
        self.match_producto_riqra()