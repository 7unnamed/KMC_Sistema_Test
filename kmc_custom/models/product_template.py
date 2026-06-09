# -*- coding: utf-8 -*-

import requests
import json
import pytz
import math

from dateutil.relativedelta import relativedelta
from datetime import datetime

from odoo import fields, models, api
from odoo.exceptions import UserError,AccessError



class ProductTemplate(models.Model):
    _inherit = "product.template"

    origen = fields.Selection(selection=[
        ('nacional', 'Nacional'),
        ('importado', 'Importadas'),
    ], string='Origen')
    cod_kmc = fields.Char(string='Código KMC')
    ean14 = fields.Char(string='EAN 14')
    ean13 = fields.Char(string='EAN 13')
    linea_id = fields.Many2one(
        comodel_name='linea',
        string='Línea',
    )
    marca_id = fields.Many2one(
        comodel_name='marca',
        string='Marca',
    )
    tipo = fields.Char(string='Tipo')
    tamano = fields.Char(string='Tamaño')
    cod_generado = fields.Char(string='Código generado')
    registro_sanitario = fields.Char(string='Registro sanitario')
    empaque_primario = fields.Many2one(
        comodel_name='empaque',
        string='Empaque primario',
    )
    empaque_secundario = fields.Many2one(
        comodel_name='empaque',
        string='Empaque secundario',
    )
    vida_util = fields.Char(string='Tiempo vida útil')
    octogonos = fields.Many2many(
        comodel_name='octogono',
        string='Octógonos',
    )
    case = fields.Integer(string='Case Pack')
    caja_layer = fields.Integer(string='Cajas / Layer')
    caja_pallet = fields.Integer(string='Cajas / Pallet')
    layer_pallet = fields.Float(string='Layer / Pallet')
    caja_largo = fields.Float(string='Largo caja')
    caja_ancho = fields.Float(string='Ancho caja')
    caja_alto = fields.Float(string='Alto caja')
    caja_peso = fields.Float(string='Peso caja')
    unidad_alto = fields.Float(string='Alto unidad')
    unidad_ancho = fields.Float(string='Ancho unidad')
    unidad_largo = fields.Float(string='Largo unidad')
    unidad_peso = fields.Float(string='Peso unidad')
    unidad_uom_id = fields.Many2one(
        comodel_name='uom.uom',
        string='Medida unidad',
    )
    familia_id = fields.Many2one(
        comodel_name='familia',
        string='Familia',
    )
    sub_familia_id = fields.Many2one(
        comodel_name='sub.familia',
        string='Sub Familia',
    )
    ctd_layers = fields.Integer(string='Cantidad layers')
    cod_caja_orden = fields.Char(string='Cód. Caja Orden')
    upc_gtin = fields.Char(string='UPC Caja / Cod GTIN')
    numero_du = fields.Char(string='Número DU')
    riqra_id = fields.Char(string='Riqra ID')
    depreciacion = fields.Boolean(
        related='categ_id.depreciacion',
        string='Calcular depreciación',
    )
    dep_marca = fields.Char(string='Marca')
    dep_modelo = fields.Char(string='Modelo/Placa/Año')
    dep_area = fields.Char(string='Área')
    dep_fch_adquisicion = fields.Date(string='Fecha adquisición')
    dep_fch_activacion = fields.Date(string='Fecha activación')
    dep_costo = fields.Float(string='Tot. costo')
    dep_tasa = fields.Float(string='Tasa anual')
    dep_line_ids = fields.One2many(
        comodel_name='product.template.depreciacion',
        inverse_name='product_tmpl_id',
        string='Detalle depreciacion',
    )

    can_edit_cost = fields.Boolean(
        string="Puede Editar Costo",
        compute="_compute_can_edit_cost",
        store=False
    )

    @api.depends_context('uid')
    def _compute_can_edit_cost(self):
        for record in self:
            record.can_edit_cost = self.env.user.has_group('kmc_custom.can_edit_cost_price')

    @api.onchange('familia_id', 'marca_id', 'tipo', 'tamano')
    def _onchange_cod_generado(self):
        self.cod_generado = '{0}{1}{2}{3}'.format(
            self.familia_id.codigo if self.familia_id.codigo else '',
            self.marca_id.codigo if self.marca_id.codigo else '',
            self.tipo if self.tipo else '',
            self.tamano if self.tamano else '',
        )

    def match_producto_riqra(self):
        company_id = self.env['res.company'].search([
            ('vat', '=', 20516804484)
        ])
        api_key = company_id.riqra_key
        pagina = 1
        while True:
            url = '{0}products?page={1}'.format(company_id.riqra_url, pagina)
            payload = {}
            headers = {
                'api-key': api_key,
            }
            response = requests.request("GET", url, headers=headers, data=payload)
            if response.status_code == 200:
                json_response = json.loads(response.text)
                for product in json_response['data']:
                    product_id = self.env['product.template'].sudo().search([
                        ('cod_kmc', '=', product['mainVariant']['sku'])
                    ])
                    if product_id:
                        product_id.write({
                            'riqra_id': product['id']
                        })
                if json_response['pagination']['hasNextPage']:
                    pagina += 1
                else:
                    break
            else:
                raise UserError('Error al obtener los productos de Riqra')
        return self.env["ir.actions.actions"]._for_xml_id("stock.product_template_action_product")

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

    def actualizar_precio_cantidad_riqra_masivo(self):
        for record in self:
            record.actualizar_precio_cantidad_riqra()

    # @api.model_create_multi
    # def create(self, vals_list):
    #     product_ids = super(ProductTemplate, self).create(vals_list)
    #     for product_id in product_ids:
    #         product_id.crear_riqra()
    #     return product_ids

    def accion_crear_riqra(self):
        for product_id in self:
            if not product_id.riqra_id:
                product_id.crear_riqra()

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

    def obtener_subcategorias(self):
        catergorias = self.obtener_categorias()
        return catergorias[0]['subcategories']

    def obtener_categorias(self):
        company_id = self.env['res.company'].search([
            ('vat', '=', 20516804484)
        ])
        api_key = company_id.riqra_key
        url = '{0}categories'.format(company_id.riqra_url)

        payload = {}
        # TODO: COLOCAR URL Y API KEY EN UNA VARIABLE DE CONFIGURACIÓN
        headers = {
            'api-key': api_key
        }

        response = requests.request("GET", url, headers=headers, data=payload)
        if response.status_code == 200:
            json_response = json.loads(response.text)
            return json_response['data']
        raise UserError('Error al obtener las categorías de Riqra')

    def actualizar_ean(self):
        product_ids = self.search([])
        for product_id in product_ids:
            if product_id.ean13 and len(product_id.ean13) < 13:
                product_id.ean13 = product_id.ean13.zfill(13)
            if product_id.ean14 and len(product_id.ean14) < 14:
                product_id.ean14 = product_id.ean13.zfill(14)

    def actualizar_depreciacion(self):
        category_ids = self.env['product.category'].search([
            ('depreciacion', '=', True)
        ])
        product_tmpl_ids = self.search([
            ('categ_id', 'in', category_ids.ids),
            ('dep_tasa', '>', 0),
            ('dep_costo', '>', 0),
            ('dep_fch_adquisicion', '!=', False),
        ])
        for product_tmpl_id in product_tmpl_ids:
            product_tmpl_id.calcular_depreciacion()

    def calcular_depreciacion(self):
        if self.dep_tasa <= 0:
            raise UserError('La tasa anual de depreciación debe ser mayor a 0.')
        if self.dep_costo <= 0:
            raise UserError('El costo debe ser mayor a 0.')
        if not self.dep_fch_adquisicion:
            raise UserError('La fecha de adquisición es obligatorio para calcular la depreciación.')
        fch_actual = datetime.now(pytz.timezone('America/Lima')).date()
        self.dep_line_ids.unlink()
        data = []
        saldo_inicial = self.dep_costo
        acumulada = 0
        fch_inicial_dep = self.dep_fch_adquisicion.replace(day=1) + relativedelta(months=1)
        while fch_inicial_dep <= fch_actual:
            depreciacion = self.my_round(saldo_inicial * self.dep_tasa / 1200, 0)
            acumulada += depreciacion
            if acumulada <= self.dep_costo:
                neto = self.dep_costo - acumulada
                data.append((0, 0, {
                    'fecha': '{0:02d}-{1}'.format(fch_inicial_dep.month, fch_inicial_dep.year),
                    'saldo_inicial': saldo_inicial,
                    'depreciacion': depreciacion,
                    'acumulada': acumulada,
                    'neto': neto,
                }))
                fch_inicial_dep += relativedelta(months=1)
            else:
                acumulada -= depreciacion
                data.append((0, 0, {
                    'fecha': '{0:02d}-{1}'.format(fch_inicial_dep.month, fch_inicial_dep.year),
                    'saldo_inicial': saldo_inicial,
                    'depreciacion': saldo_inicial - acumulada,
                    'acumulada': saldo_inicial,
                    'neto': 0,
                }))
                break
            # if fch_inicial_dep.month == 12:
            #     saldo_inicial = neto
            # fch_inicial_dep += relativedelta(months=1)
        self.write({'dep_line_ids': data})

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)

    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        res = super().fields_view_get(view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu)
        if not self.env.user.has_group('kmc_custom.crear_producto_groups'):
            if view_type == 'kanban':
                res['arch'] = res['arch'].replace('<kanban', '<kanban create="false" delete="false"')
            if view_type == 'tree':
                res['arch'] = res['arch'].replace('<tree', '<tree create="false" delete="false"')
            if view_type == 'form':
                res['arch'] = res['arch'].replace('<form', '<form create="false" edit="false" delete="false"', 1)
        return res


class ProductTemplateDepreciacion(models.Model):
    _name = "product.template.depreciacion"

    product_tmpl_id = fields.Many2one(
        comodel_name='product.template',
        string='Producto',
    )
    fecha = fields.Char(string='Fecha')
    saldo_inicial = fields.Float(string='Saldo inicial')
    depreciacion = fields.Float(string='Depreciacion')
    acumulada = fields.Float(string='Dep. acumulada')
    neto = fields.Float(string='Valor neto')
