# -*- coding: utf-8 -*-

import requests
import json
import pytz
import logging
import time

from datetime import datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class RiqraSaleOrder(models.Model):
    _name = 'riqra.sale.order'

    name = fields.Char(string='Código')
    riqra_id = fields.Char(string='Riqra ID')
    fecha = fields.Datetime(string='Fecha')
    cliente_nombre = fields.Char(string='Cliente')
    cliente_email = fields.Char(string='Email')
    cliente_telefono = fields.Char(string='Teléfono')
    line_ids = fields.One2many(
        comodel_name='riqra.sale.order.line',
        inverse_name='riqra_sale_order_id',
        string='Líneas de pedido'
    )
    direccion_entrega = fields.Char(string='Dirección de entrega')
    direccion_referencia = fields.Char(string='Referencia')
    comprobante = fields.Char(string='Comprobante')
    descuento = fields.Monetary(string='Descuento')
    subtotal = fields.Monetary(string='Subtotal')
    impuesto = fields.Monetary(string='Impuesto')
    delivery = fields.Monetary(string='Delivery')
    total = fields.Monetary(string='Total')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.ref('base.PEN'),
    )
    sale_order_id = fields.Many2one(
        comodel_name='sale.order',
        string='Pedido de venta',
    )
    vat = fields.Char(string='VAT')
    departamento = fields.Char(string='Departamento')
    provincia = fields.Char(string='Provincia')
    distrito = fields.Char(string='Distrito')
    scheduled_date = fields.Datetime(
        string='Fecha programada de entrega',
    )

    def traer_riqra_sale_order(self):
        company_id = self.env['res.company'].search([
            ('vat', '=', 20516804484)
        ])
        api_key = company_id.riqra_key

        # Fecha en Peru
        fecha_peru = datetime.now(pytz.timezone('America/Lima')).date()
        fecha_peru_ayer = fecha_peru - relativedelta(days=1)
        fecha_peru_manana = fecha_peru + relativedelta(days=1)
        fch_ayer = '{0}-{1:02d}-{2:02d}T05:00:00Z'.format(fecha_peru_ayer.year, fecha_peru_ayer.month, fecha_peru_ayer.day)
        fch_manana = '{0}-{1:02d}-{2:02d}T05:00:00Z'.format(fecha_peru_manana.year, fecha_peru_manana.month, fecha_peru_manana.day)

        pagina = 1
        while True:
            time.sleep(3)
            url = '{0}orders?page={1}&from={2}&to={3}&status=registered'.format(
                company_id.riqra_url,
                pagina,
                fch_ayer,
                fch_manana,
            )
            payload = {}
            headers = {
                'api-key': api_key,
            }
            response = requests.request("GET", url, headers=headers, data=payload)
            if response.status_code == 200:
                json_response = json.loads(response.text)
                for order in json_response['items']:
                    riqra_sale_order_id = self.env['riqra.sale.order'].sudo().search([
                        ('riqra_id', '=', order['id'])
                    ])
                    if not riqra_sale_order_id:
                        url_detail = '{0}orders/{1}'.format(company_id.riqra_url, order['id'])
                        response_detail = requests.request("GET", url_detail, headers=headers, data=payload)
                        if response_detail.status_code == 200:
                            lineas = []
                            json_response_detail = json.loads(response_detail.text)
                            direccion_entrega = (
                                    json_response_detail['shipping']['deliveryAddress']['address'] + ' ' +
                                    json_response_detail['shipping']['deliveryAddress']['localityTree'][0]['name'] + ' ' +
                                    json_response_detail['shipping']['deliveryAddress']['localityTree'][1]['name'] + ' ' +
                                    json_response_detail['shipping']['deliveryAddress']['localityTree'][2]['name']
                            )
                            fecha = datetime.strptime(json_response_detail['createdAt'], '%Y-%m-%d %H:%M:%S') + relativedelta(hours=5)
                            scheduled_date = datetime.strptime(json_response_detail['shipping']['deliveryDate'], '%Y-%m-%d %H:%M:%S') + relativedelta(hours=5)
                            for line in json_response_detail['lineItems']:
                                lineas.append((0, 0, {
                                    'riqra_id': line['id'],
                                    'sku': line['sku'],
                                    'name': line['name'],
                                    'presentacion': line['presentation'],
                                    'cantidad': line['quantity'],
                                    'precio_unitario': line['price'],
                                    'sub_total': float(line['quantity']) * float(line['price']),
                                }))
                            cliente_nobre = ''
                            if json_response_detail['customer']['firstName']:
                                cliente_nobre = json_response_detail['customer']['firstName']
                            if json_response_detail['customer']['lastName']:
                                cliente_nobre = '{0} {1}'.format(cliente_nobre, json_response_detail['customer']['lastName'])
                            self.env['riqra.sale.order'].sudo().create({
                                'name': json_response_detail['code'],
                                'riqra_id': json_response_detail['id'],
                                'fecha': fecha,
                                'scheduled_date': scheduled_date,
                                'cliente_nombre': cliente_nobre,
                                'cliente_email': json_response_detail['customer']['email'],
                                'cliente_telefono': json_response_detail['customer']['phone'],
                                'direccion_entrega': direccion_entrega,
                                'direccion_referencia': json_response_detail['shipping']['deliveryAddress']['reference'],
                                'comprobante': '{0}: {1}'.format(json_response_detail['invoicing']['name'], json_response_detail['invoicing']['documentNumber']),
                                'descuento': json_response_detail['pricing']['adjustmentsTotal'],
                                'subtotal': json_response_detail['pricing']['subtotal'],
                                'impuesto': json_response_detail['pricing']['tax'],
                                'delivery': json_response_detail['pricing']['deliveryCost'],
                                'total': json_response_detail['pricing']['total'],
                                'line_ids': lineas,
                                'vat': json_response_detail['invoicing']['documentNumber'],
                                'departamento': json_response_detail['shipping']['deliveryAddress']['localityTree'][0]['name'],
                                'provincia': json_response_detail['shipping']['deliveryAddress']['localityTree'][1]['name'],
                                'distrito': json_response_detail['shipping']['deliveryAddress']['localityTree'][2]['name'],
                            })
                if json_response['pageInfo']['hasNextPage']:
                    pagina += 1
                    time.sleep(3)
                else:
                    break
            else:
                raise UserError('Error al obtener los pedidos de Riqra')

        self.search([
            ('sale_order_id', '=', False),
        ]).convertir_orden_venta()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Pedidos Riqra',
            'res_model': 'riqra.sale.order',
            'view_mode': 'tree,form',
            'target': 'main',
        }

    def convertir_orden_venta(self):
        for record in self:
            if record.sale_order_id:
                raise UserError('El pedido de venta ya fue creado para la orden de Riqra {0}'.format(record.name))
            partner_id = self.env['res.partner'].search([
                ('name', '=', record.cliente_nombre),
                ('vat', '=', record.vat)
            ], limit=1)
            if not partner_id:
                street = ''
                if record.direccion_entrega:
                    street += record.direccion_entrega
                if record.direccion_referencia:
                    street += ' ' + record.direccion_referencia
                if len(record.vat) == 11:
                    tipo_doc = self.env.ref('l10n_pe.it_RUC')
                elif len(record.vat) == 8:
                    tipo_doc = self.env.ref('l10n_pe.it_DNI')
                else:
                    tipo_doc = self.env.ref('l10n_latam_base.it_fid')
                departamento_id = self.env['res.country.state'].search([
                    ('name', '=ilike', record.departamento),
                ])
                provincia_id = self.env['res.city'].search([
                    ('name', '=ilike', record.provincia),
                    ('state_id', '=', departamento_id.id),
                ])
                distrito_id = self.env['l10n_pe.res.city.district'].search([
                    ('name', '=ilike', record.provincia),
                    ('city_id', '=', provincia_id.id),
                ])
                partner_id = record.env['res.partner'].sudo().create({
                    'name': record.cliente_nombre,
                    'email': record.cliente_email,
                    'phone': record.cliente_telefono,
                    'street': street,
                    'type': 'contact',
                    'is_company': len(record.vat) == 11,
                    'vat': record.vat,
                    'l10n_latam_identification_type_id': tipo_doc.id,
                    'state_id': departamento_id.id,
                    'city_id': provincia_id.id,
                    'l10n_pe_district': distrito_id.id,
                })
            productos = []
            for line in record.line_ids:
                product_id = record.env['product.product'].search([
                    ('cod_kmc', '=', line.sku),
                ])
                if not product_id:
                    raise UserError(
                        'No se encontró el producto con Código KMC: {0}.\n'
                        'Nombre del producto: {1}\n'
                        'Orden Riqra: {2}\n'
                        'Fecha: {3}'.format(
                            line.sku,
                            line.name,
                            record.name,
                            record.fecha.strftime("%Y-%m-%d %H:%M:%S"),
                        )
                    )
                productos.append((0, 0, {
                    'product_id': product_id.id,
                    'name': line.name,
                    'product_uom_qty': line.cantidad,
                    'price_unit': line.precio_unitario,
                }))
            record.sale_order_id = record.env['sale.order'].sudo().create({
                'partner_id': partner_id.id,
                'scheduled_date': record.scheduled_date,
                'order_line': productos,
            })

    def action_open_sale(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Pedido de venta',
            'res_model': 'sale.order',
            'view_mode': 'form',
            'res_id': self.sale_order_id.id,
        }


class RiqraSaleOrderLine(models.Model):
    _name = 'riqra.sale.order.line'

    riqra_sale_order_id = fields.Many2one(
        comodel_name='riqra.sale.order',
        string='Pedido de venta'
    )
    riqra_id = fields.Char(string='Riqra ID')
    sku = fields.Char(string='SKU')
    name = fields.Char(string='Descripción')
    presentacion = fields.Char(string='Presentación')
    cantidad = fields.Float(string='Cantidad')
    precio_unitario = fields.Monetary(string='Precio unitario')
    sub_total = fields.Monetary(string='Subtotal')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.ref('base.PEN'),
    )
