# -*- coding: utf-8 -*-

from ast import Store
import json, requests, pytz

from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError 
from bs4 import BeautifulSoup


class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'

    l10n_pe_edi_is_epicking = fields.Boolean(string="Is E-picking", default=False, copy=False)
    l10n_pe_edi_picking_sequence_id = fields.Many2one('ir.sequence', string="E-Picking Sequence", copy=False)
    l10n_pe_edi_shop_id = fields.Many2one('l10n_pe_edi.shop', string='Shop')


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    #---------SEND OSE-------------------

    l10n_pe_edi_picking_company_partner_id = fields.Many2one('res.partner', string="Company Partner", related='company_id.partner_id')
    l10n_pe_edi_picking_partner_id = fields.Many2one('res.partner', string="Partner", compute='_compute_l10n_pe_edi_picking_partner', store=True)
    l10n_pe_edi_picking_name = fields.Char(string="E-Picking Name", readonly=True, copy=False)
    l10n_pe_edi_picking_serie = fields.Char(string="Serie", store=True, readonly=True, copy=False)
    l10n_pe_edi_picking_number = fields.Integer(string="Number", store=True, readonly=True, copy=False)
    l10n_pe_edi_picking_observations = fields.Char(string='Observations', size=1000, help="If you want line breaks for the printed or PDF representation use <br>", copy=False)
    l10n_pe_edi_picking_catalog_20_id = fields.Many2one('l10n_pe_edi.catalog.20', string="Reason for transfer")
    l10n_pe_edi_picking_total_gross_weight = fields.Float(string="Total Gross Weight", default=0.0, help='Weight in Kg.')
    l10n_pe_edi_picking_number_packages = fields.Integer(string="Number Of Packages", default=0)
    l10n_pe_edi_picking_catalog_18_id = fields.Many2one('l10n_pe_edi.catalog.18', string="Transport Type")
    l10n_pe_edi_picking_catalog_18_code = fields.Char(related='l10n_pe_edi_picking_catalog_18_id.code')
    l10n_pe_edi_picking_start_transport_date = fields.Date(string="Start Transport Date", copy=False)
    l10n_pe_edi_picking_partner_for_carrier_driver = fields.Boolean(related='company_id.l10n_pe_edi_picking_partner_for_carrier_driver')
    l10n_pe_edi_picking_carrier_id = fields.Many2one('res.partner', string="Carrier")
    l10n_pe_edi_picking_carrier_doc_type = fields.Many2one('l10n_latam.identification.type', string="Carrier Document Type")
    l10n_pe_edi_picking_carrier_doc_number = fields.Char(string="Carrier Document Number")
    l10n_pe_edi_picking_carrier_name = fields.Char(string="Carrier Name")
    l10n_pe_edi_picking_carrier_license_plate = fields.Char(string="License Plate")
    l10n_pe_edi_picking_driver_id = fields.Many2one('res.partner', string="Driver")
    l10n_pe_edi_picking_driver_doc_type = fields.Many2one('l10n_latam.identification.type', string="Driver Document Type")
    l10n_pe_edi_picking_driver_doc_number = fields.Char(string="Driver Document Number")
    #RCGD 05/12/2022
    l10n_pe_edi_picking_driver_license_number = fields.Char(string="Licencia de Conducir")
    l10n_pe_edi_picking_driver_name = fields.Char(string="Driver Name")
    l10n_pe_edi_multishop = fields.Boolean('Multi-Shop', related='company_id.l10n_pe_edi_multishop')
    l10n_pe_edi_shop_id = fields.Many2one('l10n_pe_edi.shop', string='Shop', related='picking_type_id.l10n_pe_edi_shop_id', store=True)
    l10n_pe_edi_picking_partner_for_starting_arrival_point = fields.Boolean(related='company_id.l10n_pe_edi_picking_partner_for_starting_arrival_point')
    l10n_pe_edi_picking_starting_point_id = fields.Many2one('res.partner', string="Starting Point")
    l10n_pe_edi_picking_starting_point_country_id = fields.Many2one('res.country', string="Starting Point Country", related='l10n_pe_edi_picking_company_partner_id.country_id')
    l10n_pe_edi_picking_starting_point_state_id = fields.Many2one('res.country.state', string="Starting Point State")
    l10n_pe_edi_picking_starting_point_province_id = fields.Many2one('res.city', string="Starting Point Province")
    l10n_pe_edi_picking_starting_point_district_id = fields.Many2one('l10n_pe.res.city.district', string="Starting Point District")
    l10n_pe_edi_picking_starting_point_ubigeo = fields.Char(string="Starting Point Ubigeo")
    l10n_pe_edi_picking_starting_point_street = fields.Char(string="Starting Point Street")
    l10n_pe_edi_picking_arrival_point_id = fields.Many2one('res.partner', string="Arrival Point")
    l10n_pe_edi_picking_arrival_point_country_id = fields.Many2one('res.country', string="Arrival Point Country", related='l10n_pe_edi_picking_partner_id.country_id')
    l10n_pe_edi_picking_arrival_point_state_id = fields.Many2one('res.country.state', string="Arrival Point State")
    l10n_pe_edi_picking_arrival_point_province_id = fields.Many2one('res.city', string="Arrival Point Province")
    l10n_pe_edi_picking_arrival_point_district_id = fields.Many2one('l10n_pe.res.city.district', string="Arrival Point District")
    l10n_pe_edi_picking_arrival_point_ubigeo = fields.Char(string="Arrival Point Ubigeo")
    l10n_pe_edi_picking_arrival_point_street = fields.Char(string="Arrival Point Street")
    l10n_pe_edi_is_epicking = fields.Boolean(string="Is E-picking", readonly=True, copy=False)
    l10n_pe_edi_ose_accepted = fields.Boolean('Sent to PSE/OSE', related='l10n_pe_edi_request_id.ose_accepted', store=True)
    l10n_pe_edi_request_id = fields.Many2one('l10n_pe_edi.request', string='PSE/OSE request', copy=False)
    l10n_pe_edi_response = fields.Text('Response', related='l10n_pe_edi_request_id.response', store=True)      
    l10n_pe_edi_sunat_accepted = fields.Boolean('Accepted by SUNAT', related='l10n_pe_edi_request_id.sunat_accepted', store=True)
    # solicitante_oc = fields.Many2one('res.users', string="Solicitante")
    # aprobado_por = fields.Many2one('res.partner', string="Aprobado por:")
    # solicitante = fields.Many2one('res.partner', string="Solicitado por:")
    # incoming = fields.Selection([
    # ('incoming1', 'Ingreso de mercadería por compra'),
    # ('incoming2', 'Ingreso de mercadería por compra con despacho directo desde proveedor a obra'),
    # ('incoming3', 'Ingreso de materiales o insumos'),
    # ('incoming4', 'Ingreso de activos fijos'),
    # ('incoming5', 'Ingreso de muebles de clientes'),
    # ('incoming6', 'Ingreso de muebles reciclados')
    # ], string='Tipos de Ingreso')
    #
    # internal = fields.Selection([
    # ('internal1', 'Transferencia de Almacén a obra'),
    # ('internal2', 'Retorno de materiales no consumidos de obra'),
    # ('internal3', 'Transferencia de insumos'),
    # ('internal4', 'Salida de herramientas'),
    # ('internal5', 'Ingreso de herramientas'),
    # ('internal6', 'Retorno de herramientas'),
    # ('internal7', 'Salida de materiales')
    # ], string='Tipo de Transferencia Interna')
    #
    # outgoing = fields.Selection([
    # ('outgoing1', 'Despacho de materiales para consumo en obra'),
    # ('outgoing2', 'Despacho de productos terminados'),
    # ('outgoing3', 'Despacho de muebles de clientes (sin transformación)'),
    # ('outgoing4', 'Baja o eliminación de productos'),
    # ('outgoing5', 'Despacho de materiales por consumo')
    # ], string='Tipo de Despacho')
    # entrega_en_obra = fields.Boolean(string="Entrega en Obra?" )
    #
    # analytic_account_id = fields.Many2one(
    #     comodel_name="account.analytic.account",
    #     store=True,
    #     string="Centro de Costo",
    #     compute="_compute_analytic_account",
    #     inverse="_inverse_analytic_account",
    # )

    # @api.depends("move_lines.analytic_account_id")
    # def _compute_analytic_account(self):
    #     for rec in self:
    #         stock_move = rec.mapped("move_lines.analytic_account_id")
    #         if len(stock_move) == 1:
    #             rec.analytic_account_id = stock_move
    #         else:
    #             rec.analytic_account_id = False

    # def _inverse_analytic_account(self):
    #     for rec in self:
    #         if rec.analytic_account_id:
    #             for line in rec.move_lines:
    #                 line.analytic_account_id = rec.analytic_account_id

    # @api.onchange('analytic_account_id')
    # def _carga_note(self):
    #     for rec in self:
    #      rec.note =rec.analytic_account_id.name

    # @api.onchange('origin')
    # def _traer_data_oc(self):
    #     try:
    #         purchase_order = self.env['purchase.order']
    #         sale_order = self.env['sale.order']
    #         for guia in self:
    #             origen = guia.origin
    #             purchase_order = purchase_order.search([['name','=', origen]])
    #             sale_order = sale_order.search([['name','=', origen]])
    #             if origen:
    #                 if origen[0:1] == 'P':
    #                     guia.analytic_account_id= purchase_order.mapped("account_analytic_id")
    #                     guia.move_line_ids_without_package.analytic_account_id= purchase_order.mapped("account_analytic_id")
    #                     guia.move_lines.analytic_account_id= purchase_order.mapped("account_analytic_id")
    #                     guia.solicitante_oc= purchase_order.mapped("solicitante_oc")
    #                     guia.entrega_en_obra=purchase_order.entrega_en_obra
    #                 elif origen[0:1] == 'S':
    #                     guia.analytic_account_id= sale_order.mapped("analytic_account_id")
    #                     guia.move_line_ids_without_package.analytic_account_id= sale_order.mapped("analytic_account_id")
    #                     guia.move_lines.analytic_account_id= sale_order.mapped("analytic_account_id")
    #                     guia.solicitante_oc= sale_order.mapped("user_id")
    #
    #     except Exception as e:
    #        raise UserError("Consulte con el administrador del sistema Error:" + str(e))
                     
    def _compute_serie_number(self):
        for rec in self:
            if rec.l10n_pe_edi_picking_name:
                name = rec.l10n_pe_edi_picking_name.split('-')
                if len(name) == 2:
                    rec.l10n_pe_edi_picking_serie = name[0]
                    rec.l10n_pe_edi_picking_number = int(name[1])
    
    @api.depends('partner_id')
    def _compute_l10n_pe_edi_picking_partner(self):
        for rec in self:
            rec.l10n_pe_edi_picking_partner_id = rec.partner_id.commercial_partner_id
    
    @api.onchange('l10n_pe_edi_picking_starting_point_id')
    def _onchange_starting_point(self):
        if self.l10n_pe_edi_picking_starting_point_id and self.l10n_pe_edi_picking_starting_point_id.l10n_pe_district:
            self.l10n_pe_edi_picking_starting_point_state_id = self.l10n_pe_edi_picking_starting_point_id.state_id.id
            self.l10n_pe_edi_picking_starting_point_district_id = self.l10n_pe_edi_picking_starting_point_id.l10n_pe_district.id
            self.l10n_pe_edi_picking_starting_point_street = self.l10n_pe_edi_picking_starting_point_id.street

    @api.onchange('l10n_pe_edi_picking_arrival_point_id')
    def _onchange_arrival_point(self):
        if self.l10n_pe_edi_picking_arrival_point_id and self.l10n_pe_edi_picking_arrival_point_id.l10n_pe_district:
            self.l10n_pe_edi_picking_arrival_point_district_id = self.l10n_pe_edi_picking_arrival_point_id.l10n_pe_district.id
            self.l10n_pe_edi_picking_arrival_point_street = self.l10n_pe_edi_picking_arrival_point_id.street
    
    @api.onchange('l10n_pe_edi_picking_starting_point_district_id')
    def _onchange_starting_point_district(self):
        if self.l10n_pe_edi_picking_starting_point_district_id:
            self.l10n_pe_edi_picking_starting_point_ubigeo = self.l10n_pe_edi_picking_starting_point_district_id.code
            if self.l10n_pe_edi_picking_starting_point_district_id.city_id:
                self.l10n_pe_edi_picking_starting_point_province_id = self.l10n_pe_edi_picking_starting_point_district_id.city_id.id
    
    @api.onchange('l10n_pe_edi_picking_arrival_point_district_id')
    def _onchange_arrival_point_district(self):
        if self.l10n_pe_edi_picking_arrival_point_district_id:
            self.l10n_pe_edi_picking_arrival_point_ubigeo = self.l10n_pe_edi_picking_arrival_point_district_id.code
            if self.l10n_pe_edi_picking_arrival_point_district_id.city_id:
                self.l10n_pe_edi_picking_arrival_point_province_id = self.l10n_pe_edi_picking_arrival_point_district_id.city_id.id
    
    @api.onchange('l10n_pe_edi_picking_starting_point_province_id')
    def _onchange_starting_point_province(self):
        if self.l10n_pe_edi_picking_starting_point_province_id and self.l10n_pe_edi_picking_starting_point_province_id.state_id:
            self.l10n_pe_edi_picking_starting_point_state_id = self.l10n_pe_edi_picking_starting_point_province_id.state_id.id
        res = {}
        res['domain'] = {}
        res['domain']['l10n_pe_edi_picking_starting_point_district_id'] = []
        if self.l10n_pe_edi_picking_starting_point_province_id:
            res['domain']['l10n_pe_edi_picking_starting_point_district_id'] += [('city_id','=',self.l10n_pe_edi_picking_starting_point_province_id.id)]
        return res
    
    @api.onchange('l10n_pe_edi_picking_arrival_point_province_id')
    def _onchange_arrival_point_province(self):
        if self.l10n_pe_edi_picking_arrival_point_province_id and self.l10n_pe_edi_picking_arrival_point_province_id.state_id:
            self.l10n_pe_edi_picking_arrival_point_state_id = self.l10n_pe_edi_picking_arrival_point_province_id.state_id.id
        res = {}
        res['domain'] = {}
        res['domain']['l10n_pe_edi_picking_arrival_point_district_id'] = []
        if self.l10n_pe_edi_picking_arrival_point_province_id:
            res['domain']['l10n_pe_edi_picking_arrival_point_district_id'] += [('city_id','=',self.l10n_pe_edi_picking_arrival_point_province_id.id)]
        return res

    @api.onchange('l10n_pe_edi_picking_starting_point_state_id')
    def _onchange_starting_point_state(self):
        if self.l10n_pe_edi_picking_starting_point_state_id and self.l10n_pe_edi_picking_starting_point_state_id.country_id:
            self.l10n_pe_edi_picking_starting_point_country_id = self.l10n_pe_edi_picking_starting_point_state_id.country_id.id
        res = {}
        res['domain'] = {}
        res['domain']['l10n_pe_edi_picking_starting_point_province_id'] = []
        if self.l10n_pe_edi_picking_starting_point_state_id:
            res['domain']['l10n_pe_edi_picking_starting_point_province_id'] += [('state_id','=',self.l10n_pe_edi_picking_starting_point_state_id.id)]
        return res
    
    @api.onchange('l10n_pe_edi_picking_arrival_point_state_id')
    def _onchange_arrival_point_state(self):
        if self.l10n_pe_edi_picking_arrival_point_state_id and self.l10n_pe_edi_picking_arrival_point_state_id.country_id:
            self.l10n_pe_edi_picking_arrival_point_country_id = self.l10n_pe_edi_picking_arrival_point_state_id.country_id.id
        res = {}
        res['domain'] = {}
        res['domain']['l10n_pe_edi_picking_arrival_point_province_id'] = []
        if self.l10n_pe_edi_picking_arrival_point_state_id:
            res['domain']['l10n_pe_edi_picking_arrival_point_province_id'] += [('state_id','=',self.l10n_pe_edi_picking_arrival_point_state_id.id)]
        return res
    
    @api.onchange('l10n_pe_edi_picking_carrier_id')
    def _onchange_carrier(self):
        if self.l10n_pe_edi_picking_carrier_id:
            self.l10n_pe_edi_picking_carrier_doc_type = self.l10n_pe_edi_picking_carrier_id.l10n_latam_identification_type_id.id
            self.l10n_pe_edi_picking_carrier_doc_number = self.l10n_pe_edi_picking_carrier_id.vat
            self.l10n_pe_edi_picking_carrier_name = self.l10n_pe_edi_picking_carrier_id.name
    
    @api.onchange('l10n_pe_edi_picking_driver_id')
    def _onchange_driver(self):
        if self.l10n_pe_edi_picking_driver_id:
            self.l10n_pe_edi_picking_driver_doc_type = self.l10n_pe_edi_picking_driver_id.l10n_latam_identification_type_id.id
            self.l10n_pe_edi_picking_driver_doc_number = self.l10n_pe_edi_picking_driver_id.vat
            self.l10n_pe_edi_picking_driver_name = self.l10n_pe_edi_picking_driver_id.name
            self.l10n_pe_edi_picking_driver_license_number = self.l10n_pe_edi_picking_driver_id.license

    
    @api.onchange('l10n_pe_edi_picking_carrier_doc_type', 'l10n_pe_edi_picking_carrier_doc_number')
    def _onchange_carrier_doc_type(self):
        if not self.l10n_pe_edi_picking_partner_for_carrier_driver and self.l10n_pe_edi_picking_carrier_doc_type and self.l10n_pe_edi_picking_carrier_doc_number:
            if self.l10n_pe_edi_picking_carrier_doc_type.l10n_pe_vat_code == '1':
                result = self.env['res.partner'].l10n_pe_dni_connection(self.l10n_pe_edi_picking_carrier_doc_number)
                self.l10n_pe_edi_picking_carrier_name = str(result['nombre'] or '').strip()
            if self.l10n_pe_edi_picking_carrier_doc_type.l10n_pe_vat_code == '6':
                result = self.env['res.partner'].l10n_pe_ruc_connection(self.l10n_pe_edi_picking_carrier_doc_number)
                if result:
                    self.l10n_pe_edi_picking_carrier_name = str(result['business_name']).strip()
    
    @api.onchange('l10n_pe_edi_picking_driver_doc_type', 'l10n_pe_edi_picking_driver_doc_number')
    def _onchange_driver_doc_type(self):
        if not self.l10n_pe_edi_picking_partner_for_carrier_driver and self.l10n_pe_edi_picking_driver_doc_type and self.l10n_pe_edi_picking_driver_doc_number:
            if self.l10n_pe_edi_picking_driver_doc_type.l10n_pe_vat_code == '1':
                result = self.env['res.partner'].l10n_pe_dni_connection(self.l10n_pe_edi_picking_driver_doc_number)
                self.l10n_pe_edi_picking_driver_name = str(result['nombre'] or '').strip()
            if self.l10n_pe_edi_picking_driver_doc_type.l10n_pe_vat_code == '6':
                result = self.env['res.partner'].l10n_pe_ruc_connection(self.l10n_pe_edi_picking_driver_doc_number)
                if result:
                    self.l10n_pe_edi_picking_driver_name = str(result['business_name']).strip()

    #-----------METHODS---------------------------

    def convert_date_to_timezone(self, date_time):
        if self.env.user.tz:
            tz = pytz.timezone(self.env.user.tz)
            return pytz.utc.localize(date_time).astimezone(tz)
        else:
            return date_time

    def name_get(self):
        result = []
        for record in self:
            if self.env.context.get('e_picking_name', False):
                # Only goes off when the custom_search is in the context values.
                result.append((record.id, "{}".format(record.l10n_pe_edi_picking_name)))
            else:
                result.append((record.id, record.name))
        return result

    def convert_to_epicking(self):
        if self.state != 'done':
            raise UserError(_("This document cannot be converted to electronic picking. The picking should be done"))
        if self.picking_type_id.l10n_pe_edi_is_epicking:
            if self.l10n_pe_edi_picking_partner_id.l10n_latam_identification_type_id and self.l10n_pe_edi_picking_partner_id.l10n_latam_identification_type_id.l10n_pe_vat_code in ['6','1','-','4','7','A','0'] and self.l10n_pe_edi_picking_partner_id.vat:
                self.l10n_pe_edi_is_epicking = True
                if not self.l10n_pe_edi_picking_name:
                    self.l10n_pe_edi_picking_name = self.get_guia_sequence()
            else:
                raise UserError(_("This document cannot be converted to electronic picking. The client does not have a valid document type"))
        else:
            raise UserError(_("You cannot convert this document to electronic picking. Configure the settings of 'Picking operation type'"))
        self._compute_serie_number()

    def get_guia_sequence(self):
        return self.picking_type_id.l10n_pe_edi_picking_sequence_id.next_by_id()

    def _get_picking_lines_values_odoofact(self, lines):
        data = []
        for item in lines:
            values = {
                'unidad_de_medida': item.product_uom_id and 
                                    (item.product_uom_id.l10n_pe_edi_uom_code_id and item.product_uom_id.l10n_pe_edi_uom_code_id.code or False) or 'NIU',
                'codigo': item.product_id.default_code or '',
                'descripcion': item.move_id.description_picking,
                'cantidad': item.qty_done,
            }
            data.append(values)
        return data
    
    @api.model
    def _get_partner_address(self, partner):
        res = ''
        if partner:
            if partner.street:
                res += partner.street
            if partner.street_number:
                res += ' ' + partner.street_number
            if partner.street_number2:
                res += ', ' + partner.street_number2
            # if partner.l10n_pe_district:
            #     res += ', ' + partner.l10n_pe_district.name
            # if partner.city_id:
            #     res += ', ' + partner.city_id.name
            # if partner.state_id:
            #     res += ', ' + partner.state_id.name
        return res

    def _get_picking_values_odoofact(self):
        values = {
            'company_id': self.company_id.id,
            'l10n_pe_edi_shop_id': self.l10n_pe_edi_shop_id and self.l10n_pe_edi_shop_id.id or False,
            'picking_id': self.id,
            'operacion': "generar_guia",
            'tipo_de_comprobante': 7,
            'serie': str(self.l10n_pe_edi_picking_serie),
            'numero': self.l10n_pe_edi_picking_number,
            'cliente_tipo_de_documento': str(self.l10n_pe_edi_picking_partner_id.l10n_latam_identification_type_id and self.l10n_pe_edi_picking_partner_id.l10n_latam_identification_type_id.l10n_pe_vat_code) if self.l10n_pe_edi_picking_partner_id.l10n_latam_identification_type_id else '1',
            'cliente_numero_de_documento': self.l10n_pe_edi_picking_partner_id.vat,      
            'cliente_denominacion': self.l10n_pe_edi_picking_partner_id.name,
            'cliente_direccion': self._get_partner_address(self.partner_id),
            'observaciones': self.get_observaciones(),
            'fecha_de_emision': self.date_done and self.convert_date_to_timezone(self.date_done).strftime("%d-%m-%Y") or '',
            'motivo_de_traslado': self.l10n_pe_edi_picking_catalog_20_id and self.l10n_pe_edi_picking_catalog_20_id.code or '',
            'peso_bruto_total': self.l10n_pe_edi_picking_total_gross_weight or 0.0,
            'peso_bruto_unidad_de_medida':'KGM',
            'numero_de_bultos': self.l10n_pe_edi_picking_number_packages or 0,
            'tipo_de_transporte': self.l10n_pe_edi_picking_catalog_18_id and self.l10n_pe_edi_picking_catalog_18_id.code or '',
            'fecha_de_inicio_de_traslado': self.l10n_pe_edi_picking_start_transport_date and self.l10n_pe_edi_picking_start_transport_date.strftime('%d-%m-%Y') or '',
            'transportista_documento_tipo': self.l10n_pe_edi_picking_carrier_doc_type and self.l10n_pe_edi_picking_carrier_doc_type.l10n_pe_vat_code or '-',
            'transportista_documento_numero': self.l10n_pe_edi_picking_carrier_doc_number or '-',
            'transportista_denominacion': self.l10n_pe_edi_picking_carrier_name or '-',
            'transportista_placa_numero': self.l10n_pe_edi_picking_carrier_license_plate or '-',
            'conductor_documento_tipo': self.l10n_pe_edi_picking_driver_doc_type and self.l10n_pe_edi_picking_driver_doc_type.l10n_pe_vat_code or '-',
            'conductor_numero_licencia': self.l10n_pe_edi_picking_driver_license_number or '-',
            'conductor_documento_numero': self.l10n_pe_edi_picking_driver_doc_number or '-',
            'conductor_denominacion': self.l10n_pe_edi_picking_driver_name or '-',
            'punto_de_partida_ubigeo': self.l10n_pe_edi_picking_starting_point_ubigeo,
            'punto_de_partida_direccion': self.l10n_pe_edi_picking_starting_point_street,
            'punto_de_llegada_ubigeo': self.l10n_pe_edi_picking_arrival_point_ubigeo,
            'punto_de_llegada_direccion': self.l10n_pe_edi_picking_arrival_point_street,
            'enviar_automaticamente_a_la_sunat': "true",
            'enviar_automaticamente_al_cliente': "false",
            'codigo_unico': '%s|%s|%s-%s' %('odoo',self.company_id.partner_id.vat,self.l10n_pe_edi_picking_serie,str(self.l10n_pe_edi_picking_number)),
            'items': self._get_picking_lines_values_odoofact(self.move_line_ids_without_package.filtered(lambda x: x.qty_done > 0)),
        }
        return values

    def get_observaciones(self):
        return ' '.join(BeautifulSoup(self.note, "html.parser").stripped_strings) if self.note else '-'

    def _get_picking_values_check_odoofact(self):
        """
        Prepare the dict of values to create the request for checking the document status. Valid for Nubefact.
        """
        self.ensure_one()
        values = {    
            'company_id': self.company_id.id,
            'operacion': 'consultar_guia',
            'tipo_de_comprobante': 7,
            'serie': self.l10n_pe_edi_picking_serie,
            'numero': str(self.l10n_pe_edi_picking_number)
        }
        return values

    def _get_ose_supplier(self):
        if not self.company_id.l10n_pe_edi_ose_id:
            raise UserError(_('Please select a PSE/OSE supplier for the company %s')%(self.company_id.name,))
        return self.company_id.l10n_pe_edi_ose_id.code

    def action_document_send(self):
        if not self.l10n_pe_edi_is_epicking:
            raise UserError(_("The Picking is not a Electronic Document"))
        if not self.l10n_pe_edi_picking_carrier_doc_type and not self.l10n_pe_edi_picking_carrier_doc_number and self.l10n_pe_edi_picking_catalog_18_code == '01':
            raise UserError(_("Carrier doesn't have document number or document type assigned"))
        if not self.l10n_pe_edi_picking_driver_doc_type and not self.l10n_pe_edi_picking_driver_doc_number and self.l10n_pe_edi_picking_catalog_18_code == '02':
            raise UserError(_("Driver doesn't  have document number or document type assigned"))
        for picking in self:
            if picking.state == 'draft':
                continue
            if picking.company_id.l10n_pe_edi_multishop and not picking.l10n_pe_edi_shop_id:
                raise UserError(_("Review the Journal configuration and select a shop: \n Journal: %s")% (move.journal_id.name))
            ose_supplier = picking._get_ose_supplier()
            vals = getattr(picking,'_get_picking_values_%s' % ose_supplier)()
            if not picking.l10n_pe_edi_request_id:
                l10n_pe_edi_request_id = self.env['l10n_pe_edi.request'].create({
                    'company_id': picking.company_id.id,
                    'document_number': picking.l10n_pe_edi_picking_name,
                    'l10n_pe_edi_shop_id': picking.l10n_pe_edi_shop_id and picking.l10n_pe_edi_shop_id.id or False,
                    'model': self._name, 
                    'res_id': self.id, 
                    'type': 'picking', 
                    'document_date': picking.date_done})
                picking.write({'l10n_pe_edi_request_id': l10n_pe_edi_request_id})
            else:
                l10n_pe_edi_request_id = picking.l10n_pe_edi_request_id
            if not picking.l10n_pe_edi_ose_accepted:
                l10n_pe_edi_request_id.action_api_connect(vals)
            else:
                picking.action_document_check()
    
    def action_document_check(self):
        """
        Send the request for Checking document status for electronic pickings
        """
        for picking in self:
            ose_supplier = picking._get_ose_supplier()
            vals = getattr(picking,'_get_picking_values_check_%s' % ose_supplier)()
            if picking.l10n_pe_edi_request_id:
                picking.l10n_pe_edi_request_id.action_api_connect(vals)

    @api.model
    def cron_send_pickings(self):
        picking_ids = self.env['stock.picking'].search([
            ('l10n_pe_edi_is_epicking','=',True),
            ('state','not in',['draft','cancel']),
            ('l10n_pe_edi_ose_accepted','=',False)]).filtered(lambda inv: inv.scheduled_date != False)
        for picking in picking_ids:
            picking.action_document_send()
    
    @api.model
    def cron_check_pickings(self):
        picking_ids = self.env['stock.picking'].search([
            ('l10n_pe_edi_is_epicking','=',True),
            ('state','not in',['draft','cancel']),
            ('l10n_pe_edi_ose_accepted','=',True),
            ('l10n_pe_edi_sunat_accepted','=',False)]).filtered(lambda inv: inv.scheduled_date != False)
        for picking in picking_ids:
            picking.action_document_check()
    
    def action_open_edi_request(self):
        """ 
        This method opens the EDI request 
        """
        self.ensure_one()
        if self.l10n_pe_edi_request_id:
            return {
                'name': _('EDI Request'),
                'view_mode': 'form',
                'res_model': 'l10n_pe_edi.request',
                'res_id': self.l10n_pe_edi_request_id.id,
                'type': 'ir.actions.act_window',
            }
        return True

    # @api.model
    # def create(self, vals):
    #     picking_id = super(StockPicking, self).create(vals)
    #     picking_id._inverse_analytic_account()
    #     return picking_id
