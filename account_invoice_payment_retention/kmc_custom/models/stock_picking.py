# -*- coding: utf-8 -*-

import requests
import json
import logging

from odoo import fields, models, api
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    @api.depends('location_id')
    def _compute_es_devolucion(self):
        for record in self:
            record.es_devolucion = record.location_id == self.env.ref('stock.stock_location_customers')

    state = fields.Selection(selection_add=[
        ('facturado', 'Facturado'),
        ('transito', 'Tránsito'),
        ('entregado', 'Entregado'),
        ('parcial', 'Entregado parcial'),
        ('devuelto', 'Devuelto'),
        ('cancel',),
    ])
    incoming = fields.Selection(selection=[
        ('incoming1', 'Ingreso por compra'),
        ('incoming2', 'Ingreso por devolución'),
    ], string='Tipos de Ingreso')
    motivo_devolucion = fields.Selection(selection=[
        ('mot_dev1', 'Actualización certificado'),
        ('mot_dev2', 'Caja con variedad mezclada - productos'),
        ('mot_dev3', 'Caja de origen faltante unidades'),
        ('mot_dev4', 'Calidad del producto - derretido'),
        ('mot_dev5', 'Error picking - faltante'),
        ('mot_dev6', 'Etiqueta con fecha errada'),
        ('mot_dev7', 'Etiqueta de origen rota'),
        ('mot_dev8', 'Fecha corta TVU'),
        ('mot_dev9', 'Fecha no legible'),
        ('mot_dev10', 'Producto de origen sin fecha impresa'),
        ('mot_dev11', 'Producto mal estado abollado'),
        ('mot_dev12', 'Registro con diferentes lotes'),
        ('mot_dev13', 'Error de digitación'),
        ('mot_dev14', 'Tienda cerrada'),
        ('mot_dev15', 'Actualización data logística EAM'),
        ('mot_dev16', 'Error de pedido - cliente'),
        ('mot_dev17', 'No solicitud del cliente'),
    ], string='Motivo de devolución')
    internal = fields.Selection(selection=[
        ('internal1', 'Transferencia gratuita por muestras'),
        ('internal2', 'Transferencia gratuita por bonificación'),
        ('internal3', 'Transferencia gratuita por donación'),
        ('internal4', 'Transferencia gratuita por consumo interno'),
        ('internal5', 'Transferencia interna entre almacenes'),
    ], string='Tipo de Transferencia Interna')
    outgoing = fields.Selection(selection=[
        ('outgoing1', 'Despacho con cita asignada'),
        ('outgoing2', 'Despacho sin cita definida'),
        ('outgoing3', 'Muestra'),
        ('outgoing4', 'Bonificación'),
        ('outgoing5', 'Donación'),
        ('outgoing6', 'Merma'),
        ('outgoing7', 'Devolución – producto en mal estado'),
        ('outgoing8', 'Devolución – error de digitación'),
        ('outgoing9', 'Devolución – caja con productos mezclados'),
    ], string='Tipo de Despacho')
    l10n_pe_edi_picking_carrier_id = fields.Many2one(
        default=lambda self: self.env.company.partner_id,
    )
    l10n_pe_edi_picking_starting_point_id = fields.Many2one(
        default=lambda self: self.env.company.partner_id,
    )
    nro_oc = fields.Char(string='Nro. OC')
    cliente_devuelve_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente que devuelve',
    )
    es_devolucion = fields.Boolean(
        string='Es devolución',
        compute='_compute_es_devolucion',
    )
    usuario_responsable = fields.Many2one(
        related='sale_id.usuario_responsable',
        string='Usuario responsable',
    )

    def cambiar_facturado(self):
        pickings = self.filtered(lambda r: r.state != 'done')
        if pickings:
            raise UserError('Solo se pueden cambiar a "Facturado" las transferencias en estado "Preparado"')
        self.write({'state': 'facturado'})
        company_id = self.env['res.company'].search([
            ('vat', '=', 20516804484)
        ])
        api_key = company_id.riqra_key
        for record in self:
            if record.sale_id:
                riqra_sale_order_id = self.env['riqra.sale.order'].search([
                    ('sale_order_id', '=', record.sale_id.id),
                ])
                if riqra_sale_order_id:
                    api_key = api_key
                    url = '{0}orders/statuses'.format(company_id.riqra_url)
                    payload = json.dumps({
                        "orderIds": [
                            riqra_sale_order_id.riqra_id
                        ],
                        "status": "billed"
                    })
                    headers = {
                        'api-key': api_key,
                        'Content-Type': 'application/json'
                    }
                    response = requests.request("POST", url, headers=headers, data=payload)

    def cambiar_transito(self):
        pickings = self.filtered(lambda r: r.state != 'facturado')
        if pickings:
            raise UserError('Solo se pueden cambiar a "Tránsito" las transferencias en estado "Facturado"')
        self.write({'state': 'transito'})
        company_id = self.env['res.company'].search([
            ('vat', '=', 20516804484)
        ])
        api_key = company_id.riqra_key
        for record in self:
            if record.sale_id:
                riqra_sale_order_id = self.env['riqra.sale.order'].search([
                    ('sale_order_id', '=', record.sale_id.id),
                ])
                if riqra_sale_order_id:
                    api_key = api_key
                    url = '{0}orders/statuses'.format(company_id.riqra_url)
                    payload = json.dumps({
                        "orderIds": [
                            riqra_sale_order_id.riqra_id
                        ],
                        "status": "en-ruta"
                    })
                    headers = {
                        'api-key': api_key,
                        'Content-Type': 'application/json'
                    }
                    response = requests.request("POST", url, headers=headers, data=payload)

    def cambiar_entregado(self):
        pickings = self.filtered(lambda r: r.state != 'transito')
        if pickings:
            raise UserError('Solo se pueden cambiar a "Entregado" las transferencias en estado "Tránsito"')
        self.write({'state': 'entregado'})
        company_id = self.env['res.company'].search([
            ('vat', '=', 20516804484)
        ])
        api_key = company_id.riqra_key
        for record in self:
            if record.sale_id:
                riqra_sale_order_id = self.env['riqra.sale.order'].search([
                    ('sale_order_id', '=', record.sale_id.id),
                ])
                if riqra_sale_order_id:
                    api_key = api_key
                    url = '{0}orders/statuses'.format(company_id.riqra_url)
                    payload = json.dumps({
                        "orderIds": [
                            riqra_sale_order_id.riqra_id
                        ],
                        "status": "delivered"
                    })
                    headers = {
                        'api-key': api_key,
                        'Content-Type': 'application/json'
                    }
                    response = requests.request("POST", url, headers=headers, data=payload)

    def cambiar_entregado_parcial(self):
        pickings = self.filtered(lambda r: r.state != 'transito')
        if pickings:
            raise UserError('Solo se pueden cambiar a "Entregado parcial" las transferencias en estado "Tránsito"')
        self.write({'state': 'parcial'})

    def cambiar_devuelto(self):
        pickings = self.filtered(lambda r: r.state not in ['transito', 'parcial'])
        if pickings:
            raise UserError('Solo se pueden cambiar a "Devuelto" las transferencias en estado "Tránsito" o "Entregado parcial"')
        self.write({'state': 'devuelto'})

    def button_validate(self):
        res = super(StockPicking, self).button_validate()
        if self.purchase_id and self.state == 'done':
            self.enviar_correo_compra()
        peso_total = 0
        for line in self.move_ids_without_package:
            peso_total += line.product_id.unidad_peso * line.quantity_done
        self.l10n_pe_edi_picking_total_gross_weight = peso_total
        return res

    def enviar_correo_compra(self):
        body = '''
            <p>Estimado(a) {0},</p>
            <p>Se ha recibido la mercadería de la orden de compra {1}.</p>
        '''.format(self.purchase_id.user_id.name, self.purchase_id.name)
        vals = {
            'subject': 'Recepción de mercadería',
            'body_html': body,
            'email_to': self.purchase_id.user_id.partner_id.email,
            'auto_delete': True,
            'email_from': self.env.user.partner_id.email,
        }
        mail_id = self.env['mail.mail'].sudo().create(vals)
        mail_id.sudo().send()

    def get_guia_sequence(self):
        if self.env.user.property_picking_sequence_id:
            return self.env.user.property_picking_sequence_id.next_by_id()
        return super(StockPicking, self).get_guia_sequence()

    def get_observaciones(self):
        res = super(StockPicking, self).get_observaciones()
        res = '{0} - EJECUTIVO: {1} - NÚMERO DEL PEDIDO: {2}'.format(
            res,
            self.usuario_responsable.name,
            self.sale_id.name if self.sale_id else '',
        )
        return res

    def report_get_cod_proveedor(self, product_id):
        codigo = ''
        if product_id.seller_ids:
            codigo = product_id.seller_ids[0].product_code
        return codigo
