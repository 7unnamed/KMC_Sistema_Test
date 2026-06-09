# -*- coding: utf-8 -*-
from odoo import models, fields, api,_
import requests
import json
import pytz
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from odoo.exceptions import ValidationError


class StockPickingGuide(models.Model):
    _name = 'stock.picking.guide'
    _description = 'Guía de Remisión Transportista'
    _rec_name = "guide_number"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    company_id = fields.Many2one('res.company', string='Compañía', default=lambda self: self.env.company, required=True)
    guide_number = fields.Char(string='Guía', readonly=True, copy=False, default="Nuevo")

    def _default_start_transport_date(self):
        lima_tz = pytz.timezone('America/Lima')
        return datetime.now(lima_tz).date()

    start_transport_date = fields.Date(
        string='Fecha de Traslado',
        required=True,
        default=_default_start_transport_date
    )

    document_type_nub = fields.Selection([
        ('8', 'GRT'),
    ], string='Tipo de documento', default='8', required=True)
    transport_reason = fields.Selection([
        ('01', 'Venta'), ('02', 'Compra'), ('03', 'Traslado entre locales'),
        ('04', 'Consignación'), ('05', 'Devolución'), ('06', 'Otros')
    ], string='Motivo', required=True)

    #Datos de Partida

    #Remitente
    transport_ruc = fields.Char(string='RUC', related='transport_company.vat', readonly=True)
    transport_company = fields.Many2one('res.partner', string="Remitente", required=True,  domain=[('active', '=', True)])
    child_address = fields.Many2one(
        'res.partner',
        string='Dirección de Salida',
        domain="[('id', 'child_of', transport_company)]"
    )
    departure_address = fields.Char(
        string='Dirección',
        compute='_compute_departure_address',
        store=True
    )
    departure_ubigeo = fields.Char(
        string='Ubigeo',
        compute='_compute_departure_address',
        store=True
    )

    has_child_addresses = fields.Boolean(
        string="Tiene direcciones hijas",
        compute="_compute_has_child_addresses",
        store=True
    )

    vehicle_plate = fields.Char(string='Placa del Vehículo', required=True)

    # Destinatario
    recipient_name = fields.Many2one('res.partner', string="Destinatario", required=True, domain=[('active', '=', True)])
    recipient_document_type = fields.Many2one('l10n_latam.identification.type', string='Tipo', related='recipient_name.l10n_latam_identification_type_id', readonly=True)
    recipient_document_number = fields.Char(string='Número', related='recipient_name.vat', readonly=True)
    arrival_address = fields.Char(string='Dirección',related='recipient_name.street', readonly=True)
    arrival_ubigeo = fields.Char(string='Ubigeo', related='recipient_name.zip', readonly=True)


    #Conductor
    driver_name = fields.Many2one(
        'res.partner',
        string='Conductor',
        required=True,
        domain=[('active', '=', True),('license', '!=', '')]
    )
    driver_document_type = fields.Many2one('l10n_latam.identification.type',string='Tipo', related='driver_name.l10n_latam_identification_type_id', readonly=True)
    driver_document_number = fields.Char(string='Número', related='driver_name.vat', readonly=True)
    driver_license_number = fields.Char(string='Brevete', related='driver_name.license', readonly=True)
    conductor_nombre = fields.Char(string="Nombre del Conductor", compute="_compute_driver_name", store=True)
    conductor_apellidos = fields.Char(string="Apellidos del Conductor", compute="_compute_driver_name", store=True)

    total_gross_weight = fields.Float(string='Peso Bruto Total', required=True)
    gross_weight_unit = fields.Selection([('KGM', 'Kilogramos')], string='Unidad de Peso', default='KGM', required=True)
    observations = fields.Text(string='Observaciones')
    send_json = fields.Text(string='Trama Enviada')
    received_json = fields.Text(string='Respuesta')
    link_document= fields.Char('link Documentos', store=True)
    link_pdf = fields.Char('PDF link',  store=True)
    link_xml = fields.Char('XML link',  store=True)
    link_cdr = fields.Char('CDR link',  store=True)

    state = fields.Selection([
        ('draft', 'Borrador'),
        ('confirmed', 'Confirmado'),
        ('sent', 'Enviado'),
        ('cancelled', 'Cancelado')
    ], string='Estado', default='draft', required=True)

    move_lines = fields.One2many('stock.picking.guide.line', 'guide_id', string='Productos Transportados')

    @api.model
    def create(self, vals):
        if vals.get('guide_number', 'Nuevo') == 'Nuevo':
            vals['guide_number'] = self.env['ir.sequence'].next_by_code('stock.picking.guide') or 'Nuevo'
        return super(StockPickingGuide, self).create(vals)

    @api.depends('transport_company')
    def _compute_has_child_addresses(self):
        for record in self:
            record.has_child_addresses = bool(record.transport_company.child_ids)

    @api.depends('transport_company', 'child_address')
    def _compute_departure_address(self):
        for record in self:
            if record.child_address:
                record.departure_address = record.child_address.street
                record.departure_ubigeo = record.child_address.zip
            else:
                record.departure_address = record.transport_company.street
                record.departure_ubigeo = record.transport_company.zip
    @api.depends('vehicle_plate')
    def _compute_vehicle_plate_upper(self):
        for record in self:
            if record.vehicle_plate:
                record.vehicle_plate = record.vehicle_plate.upper()

    @api.depends('driver_name')
    def _compute_driver_name(self):
        for record in self:
            full_name = record.driver_name.name if record.driver_name else ""
            name_parts = full_name.split()

            if len(name_parts) == 4:
                record.conductor_nombre = " ".join(name_parts[:2])  # Dos primeros nombres
                record.conductor_apellidos = " ".join(name_parts[2:])  # Dos apellidos
            elif len(name_parts) == 3:
                record.conductor_nombre = name_parts[0]  # Primer nombre
                record.conductor_apellidos = " ".join(name_parts[1:])  # Dos apellidos
            elif len(name_parts) == 2:
                record.conductor_nombre = name_parts[0]  # Nombre
                record.conductor_apellidos = name_parts[1]  # Apellido
            else:
                record.conductor_nombre = full_name
                record.conductor_apellidos = ""

    def send_to_nubefact(self):
        """
        Envía la Guía de Remisión a Nubefact para validación y emisión electrónica.
        """
        self.ensure_one()
        url_api = self.company_id.l10n_pe_edi_ose_url
        token = self.company_id.l10n_pe_edi_ose_token

        if not url_api or not token:
            raise ValidationError("No se ha configurado la conexión con Nubefact")

        payload = {
            "operacion": "generar_guia",
            "tipo_de_comprobante": self.document_type_nub,
            "serie": "VVV1",
            "numero": self.guide_number.split('-', 1)[1],
            "cliente_tipo_de_documento": 6,
            "cliente_numero_de_documento": self.transport_ruc,
            "cliente_denominacion": self.transport_company.name,
            "cliente_direccion": self.transport_company.street or "",
            "cliente_email": self.transport_company.email or "",
            "fecha_de_emision": (datetime.now() - timedelta(hours=5)).strftime('%d-%m-%Y'),
            "observaciones": self.observations or "",
            "peso_bruto_total": str(self.total_gross_weight),
            "peso_bruto_unidad_de_medida": self.gross_weight_unit,
            "fecha_de_inicio_de_traslado": self.start_transport_date.strftime('%d-%m-%Y'),
            "transportista_placa_numero": self.vehicle_plate,
            "conductor_documento_tipo": 1,
            "conductor_documento_numero": self.driver_document_number,
            "conductor_nombre": self.conductor_nombre,
            "conductor_apellidos": self.conductor_apellidos,
            "conductor_numero_licencia": self.driver_license_number,
            "destinatario_documento_tipo": 6,
            "destinatario_documento_numero": self.recipient_document_number,
            "destinatario_denominacion": self.recipient_name.name,
            "punto_de_partida_ubigeo": self.departure_ubigeo,
            "punto_de_partida_direccion": self.departure_address,
            "punto_de_partida_codigo_establecimiento_sunat": "0000",
            "punto_de_llegada_ubigeo": self.arrival_ubigeo,
            "punto_de_llegada_direccion": self.arrival_address,
            "punto_de_llegada_codigo_establecimiento_sunat": "0000",
            "enviar_automaticamente_al_cliente": "false",
            "formato_de_pdf": "",
            "items": [
                {
                    "unidad_de_medida": "NIU",
                    "codigo": line.product_id.cod_kmc or '',
                    "descripcion": line.product_id.name,
                    "cantidad": str(int(line.product_uom_qty))
                } for line in self.move_lines
            ]
        }

        print("Payload enviado a Nubefact:", json.dumps(payload, indent=4))


        headers = {
            'Authorization': f'Token token={token}',
            'Content-Type': 'application/json'
        }

        response = requests.post(url_api, data=json.dumps(payload), headers=headers)
        self.send_json = f"{json.dumps(payload)}"
        if response.status_code == 200:

            response_data = response.json()
            print(response_data)
            if response_data.get('aceptada_por_sunat', False):
                self.guide_number = response_data.get("numero")
                self.state = 'sent'
                self.message_post(body="Guía de Remisión enviada exitosamente a Nubefact.")
            else:
                self.message_post(body=f"Error en SUNAT: {response_data.get('sunat_description','')}")
        else:
            raise ValidationError(f"Error en la conexión con Nubefact: {response.text}")

    def consultar_guia(self):
        """
        Consulta el estado de la Guía de Remisión en Nubefact.
        """
        self.ensure_one()
        url_api = self.company_id.l10n_pe_edi_ose_url
        token = self.company_id.l10n_pe_edi_ose_token

        if not url_api or not token:
            raise ValidationError("No se ha configurado la conexión con Nubefact")

        payload = {
            "operacion": "consultar_guia",
            "tipo_de_comprobante": self.document_type_nub,
            "serie": "VVV1",
            "numero": self.guide_number.split('-', 1)[1],
        }

        headers = {
            'Authorization': f'Token token={token}',
            'Content-Type': 'application/json'
        }
        response = requests.post(url_api, data=json.dumps(payload), headers=headers)

        if response.status_code == 200:
            response_data = response.json()
            if response_data.get('aceptada_por_sunat', False):
                self.state = 'sent'
                self.message_post(body="Guía de Remisión aceptada por SUNAT.")
                self.received_json = "Guía de Remisión aceptada por SUNAT."
                self.link_document = f"{response_data.get('enlace')}"
                self.link_pdf = f"{response_data.get('enlace_del_pdf')}"
                self.link_xml = f"{response_data.get('enlace_del_xml')}"
                self.link_cdr = f"{response_data.get('enlace_del_cdr')}"
            else:
                self.message_post(
                    body=f"Guía de Remisión no aceptada por SUNAT: {response_data.get('sunat_description', 'Sin descripción.')}")
                self.received_json = f"Guía de Remisión no aceptada por SUNAT: {response_data.get('sunat_description', 'Sin descripción.')}"
        else:
            raise ValidationError(f"Error en la conexión con Nubefact: {response.text}, {response}")


class StockPickingGuideLine(models.Model):
    _name = 'stock.picking.guide.line'
    _description = 'Línea de Productos de la Guía de Remisión'

    guide_id = fields.Many2one('stock.picking.guide', string='Guía de Remisión', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Producto', required=True)
    product_uom_qty = fields.Float(string='Cantidad', required=True)
    product_uom = fields.Many2one('uom.uom', related="product_id.uom_id", string='U/M', required=True)