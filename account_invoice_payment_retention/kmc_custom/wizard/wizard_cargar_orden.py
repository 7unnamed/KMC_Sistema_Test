# -*- coding: utf-8 -*-

import dateutil.parser
import base64
import xlrd

from datetime import time, datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardCargarOrden(models.TransientModel):
    _name = "wizard.cargar.orden"

    tipo = fields.Selection(selection=[
        ('spsa', 'SPSA'),
        ('cencosud', 'Cencosud'),
        ('tambo', 'Tambo'),
        ('tottus', 'Tottus'),
        ('rappi_turbo', 'Rappi Turbo'),
        ('pedidos_ya', 'Pedidos Ya'),
        ('oxxo', 'OXXO'),
        ('individual', 'Individual por dirección entrega'),
    ], string='Tipo')
    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente',
    )

    def descargar_plantilla(self):
        url = '/kmc_custom/static/plantillas/'
        if self.tipo == 'spsa':
            url = '{0}Plantilla_venta_spsa.xls'.format(url)
        if self.tipo == 'cencosud':
            url = '{0}Plantilla_venta_cencosud.xls'.format(url)
        if self.tipo == 'tambo':
            url = '{0}Plantilla_venta_tambo.xls'.format(url)
        if self.tipo == 'tottus':
            url = '{0}Plantilla_venta_tottus.xls'.format(url)
        if self.tipo == 'rappi_turbo':
            url = '{0}Plantilla_venta_rappi.xlsx'.format(url)
        if self.tipo == 'pedidos_ya':
            url = '{0}Plantilla_venta_pedidos_ya.xls'.format(url)
        if self.tipo == 'oxxo':
            url = '{0}Plantilla_venta_oxxo.xls'.format(url)
        if self.tipo == 'individual':
            url = '{0}Plantilla_venta_individual.xlsx'.format(url)
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': url,
        }

    def cargar_orden(self):
        if not self.archivo:
            raise UserError('Debe seleccionar un archivo.')
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel.')
        if self.tipo == 'spsa':
            self.cargar_orden_spsa()
        elif self.tipo == 'cencosud':
            self.cargar_orden_cencosud()
        elif self.tipo == 'tambo':
            partner_id = self.env['res.partner'].search([('vat', '=', '20563529378')], limit=1)
            if not partner_id:
                partner_id = self.env['res.partner'].create({
                    'name': 'TIENDAS TAMBO S.A.C.',
                    'vat': '20563529378',
                })
            self.cargar_orden_tambo(partner_id)
        elif self.tipo == 'tottus':
            partner_id = self.env['res.partner'].search([('vat', '=', '20508565934')], limit=1)
            if not partner_id:
                partner_id = self.env['res.partner'].create({
                    'name': 'HIPERMERCADOS TOTTUS S.A',
                    'vat': '20508565934',
                })
            self.cargar_orden_tottus(partner_id)
        elif self.tipo == 'rappi_turbo':
            self.cargar_orden_rappi_turbo()
        elif self.tipo == 'pedidos_ya':
            self.cargar_orden_pedidos_ya()
        elif self.tipo == 'oxxo':
            self.cargar_orden_oxxo()
        elif self.tipo == 'individual':
            self.cargar_orden_individual()

    def cargar_orden_spsa(self):
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)
        lineas = []
        nro_oc = False

        partner_id = self.env['res.partner'].search([('vat', '=', '20100070970')], limit=1)
        if not partner_id:
            partner_id = self.env['res.partner'].create({
                'name': 'SUPERMERCADOS PERUANOS SOCIEDAD ANONIMA \'O \' S.P.S.A.',
                'vat': '20100070970',
            })

        for fila in range(1, worksheet.nrows):
            if fila == 1:
                nro_oc = worksheet.cell(fila, 1).value
                if not nro_oc:
                    raise UserError('El campo "NRO_OC" es obligatorio en la línea número 1 del excel.')
                if isinstance(nro_oc, float):
                    nro_oc = str(int(nro_oc))
                fecha = worksheet.cell(fila, 6).value
                if not fecha:
                    raise UserError('El campo "FECHA_EMISION" es obligatorio en la línea número 1 del excel.')
                if type(fecha) == str:
                    fecha = dateutil.parser.parse(fecha).date()
                else:
                    fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()
            ean = worksheet.cell(fila, 9).value
            if not ean:
                raise UserError('El campo "EAN13" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(ean, float):
                ean = str(int(ean))
            if len(ean) < 13:
                ean = ean.zfill(13)
            product_id = self.env['product.product'].search([('ean13', '=', ean)])
            if not product_id:
                raise UserError('No se encontró un producto con EAN13: {0}, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            if len(product_id) > 1:
                product_id = product_id.filtered(lambda o: '(AS)' in o.name)
                if len(product_id) > 1:
                    raise UserError('Se encontró más de un producto con EAN13: {0} y "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                if not product_id:
                    raise UserError('No se encontró un producto con EAN13: {0} y "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                # filtrado = product_id.seller_ids.filtered(lambda x: x.name.name == 'Colombina del Peru SAC (AS)')
                # if filtrado:
                #     for product in product_id:
                #         if filtrado[0].product_tmpl_id == product.product_tmpl_id:
                #             product_id = product
                # if len(product_id) > 1:
                #     product_id = product_id[0]

            cantidad = worksheet.cell(fila, 22).value
            if not cantidad:
                raise UserError('El campo "UNIDADES_SOLICITADAS" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            precio = worksheet.cell(fila, 18).value
            if not precio:
                raise UserError('El campo "PRECIO_FINAL_NETO" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            pricelist_id = partner_id.property_product_pricelist
            precio_distinto = False
            if pricelist_id:
                product_context = dict(self.env.context, partner_id=partner_id.id, date=fecha, uom=product_id.uom_id.id)
                final_price, rule_id = pricelist_id.with_context(product_context).get_product_price_rule(product_id, cantidad, partner_id)
                base_price, currency = self.env['sale.order.line'].with_context(product_context)._get_real_price_currency(product_id, rule_id, cantidad, product_id.uom_id, pricelist_id.id)
                precio_segun_lista = max(base_price, final_price)
                if precio != precio_segun_lista:
                    precio_distinto = True

            lineas.append((0, 0, {
                'product_id': product_id.id,
                'price_unit': precio,
                'product_uom_qty': cantidad,
                'precio_distinto': precio_distinto,
            }))

        self.env['sale.order'].create({
            'partner_id': partner_id.id,
            'date_order': datetime.combine(fecha, time(5, 0, 0)),
            'nro_oc': nro_oc,
            'order_line': lineas,
        })

    def cargar_orden_cencosud(self):
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)
        lineas = []
        nro_oc = False

        partner_id = self.env['res.partner'].search([('vat', '=', '20109072177')], limit=1)
        if not partner_id:
            partner_id = self.env['res.partner'].create({
                'name': 'CENCOSUD RETAIL PERU S.A.',
                'vat': '20109072177',
            })

        for fila in range(1, worksheet.nrows):
            if fila == 1:
                nro_oc = worksheet.cell(fila, 0).value
                if not nro_oc:
                    raise UserError('El campo "Número de Orden" es obligatorio en la línea número 1 del excel.')
                if isinstance(nro_oc, float):
                    nro_oc = str(int(nro_oc))
                fecha = worksheet.cell(fila, 6).value
                if not fecha:
                    raise UserError('El campo "Fecha Emisión" es obligatorio en la línea número 1 del excel.')
                if type(fecha) == str:
                    fecha = dateutil.parser.parse(fecha).date()
                else:
                    fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()
            ean = worksheet.cell(fila, 17).value
            if not ean:
                raise UserError('El campo "EAN13" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(ean, float):
                ean = str(int(ean))
            if len(ean) < 13:
                ean = ean.zfill(13)
            if len(ean) == 13:
                product_id = self.env['product.product'].search([('ean13', '=', ean)])
            else:
                product_id = self.env['product.product'].search([('ean14', '=', ean)])
            if not product_id:
                raise UserError('No se encontró un producto con EAN13: {0}, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            if len(product_id) > 1:
                product_id = product_id.filtered(lambda o: '(AS)' in o.name)
                if len(product_id) > 1:
                    raise UserError('Se encontró más de un producto con EAN13: {0} y "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                if not product_id:
                    raise UserError('No se encontró un producto con EAN13: {0} y "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            # if len(product_id) > 1:
            #     filtrado = product_id.seller_ids.filtered(lambda x: x.name.name == 'Colombina del Peru SAC (AS)')
            #     if filtrado:
            #         for product in product_id:
            #             if filtrado[0].product_tmpl_id == product.product_tmpl_id:
            #                 product_id = product
            #     if len(product_id) > 1:
            #         product_id = product_id[0]
            precio = worksheet.cell(fila, 50).value
            if not precio:
                raise UserError('El campo "Precio Costo Empaque" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            cantidad = worksheet.cell(fila, 22).value
            if not cantidad:
                raise UserError('El campo "Empaques Pedidos" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            pricelist_id = partner_id.property_product_pricelist
            precio_distinto = False
            if pricelist_id:
                product_context = dict(self.env.context, partner_id=partner_id.id, date=fecha, uom=product_id.uom_id.id)
                final_price, rule_id = pricelist_id.with_context(product_context).get_product_price_rule(product_id, cantidad, partner_id)
                base_price, currency = self.env['sale.order.line'].with_context(product_context)._get_real_price_currency(product_id, rule_id, cantidad, product_id.uom_id, pricelist_id.id)
                precio_segun_lista = max(base_price, final_price)
                if precio != precio_segun_lista:
                    precio_distinto = True

            lineas.append((0, 0, {
                'product_id': product_id.id,
                'price_unit': precio,
                'product_uom_qty': cantidad,
                'precio_distinto': precio_distinto,
            }))

        self.env['sale.order'].create({
            'partner_id': partner_id.id,
            'date_order': datetime.combine(fecha, time(5, 0, 0)),
            'nro_oc': nro_oc,
            'order_line': lineas,
        })

    def cargar_orden_tambo(self, partner_id):
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)
        lineas = []
        nro_oc = False

        for fila in range(1, worksheet.nrows):
            if fila == 1:
                nro_oc = worksheet.cell(fila, 0).value
                if not nro_oc:
                    raise UserError('El campo "Número de la Orden" es obligatorio en la línea número 1 del excel.')
                if isinstance(nro_oc, float):
                    nro_oc = str(int(nro_oc))
                fecha = worksheet.cell(fila, 3).value
                if not fecha:
                    raise UserError('El campo "F. Solicitada de entrega" es obligatorio en la línea número 1 del excel.')
                if type(fecha) == str:
                    fecha = dateutil.parser.parse(fecha).date()
                else:
                    fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()
            ean = worksheet.cell(fila, 4).value
            if not ean:
                raise UserError('El campo "EAN del ítem" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(ean, float):
                ean = str(int(ean))
            if len(ean) < 13:
                ean = ean.zfill(13)
            product_id = self.env['product.product'].search([('ean13', '=', ean)])
            if not product_id:
                raise UserError('No se encontró un producto con EAN13: {0}, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            if len(product_id) > 1:
                product_id = product_id.filtered(lambda o: '(AS)' not in o.name)
                if len(product_id) > 1:
                    raise UserError('Se encontró más de un producto con EAN13: {0} y "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                if not product_id:
                    raise UserError('No se encontró un producto con EAN13: {0} y "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            # if len(product_id) > 1:
            #     if partner_id.vat in ['20517905454', '20508565934']:
            #         filtrado = product_id.seller_ids.filtered(lambda x: x.name.name == 'Colombina del Peru SAC (AS)')
            #         if filtrado:
            #             for product in product_id:
            #                 if filtrado[0].product_tmpl_id == product.product_tmpl_id:
            #                     product_id = product
            #     else:
            #         filtrado = product_id.seller_ids.filtered(lambda x: x.name.name == 'Colombina del Peru SAC')
            #         if filtrado:
            #             for product in product_id:
            #                 if filtrado[0].product_tmpl_id == product.product_tmpl_id:
            #                     product_id = product
            #     if len(product_id) > 1:
            #         product_id = product_id[0]
            precio = worksheet.cell(fila, 10).value
            if not precio:
                raise UserError(
                    'El campo "Precio Neto" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            cantidad = worksheet.cell(fila, 6).value
            if not cantidad:
                raise UserError(
                    'El campo "Cantidad Total" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            pricelist_id = partner_id.property_product_pricelist
            precio_distinto = False
            if pricelist_id:
                product_context = dict(self.env.context, partner_id=partner_id.id, date=fecha, uom=product_id.uom_id.id)
                final_price, rule_id = pricelist_id.with_context(product_context).get_product_price_rule(product_id, cantidad, partner_id)
                base_price, currency = self.env['sale.order.line'].with_context(product_context)._get_real_price_currency(product_id, rule_id, cantidad, product_id.uom_id, pricelist_id.id)
                precio_segun_lista = max(base_price, final_price)
                if precio != precio_segun_lista:
                    precio_distinto = True

            lineas.append((0, 0, {
                'product_id': product_id.id,
                'price_unit': precio,
                'product_uom_qty': cantidad,
                'precio_distinto': precio_distinto,
            }))

        self.env['sale.order'].create({
            'partner_id': partner_id.id,
            'date_order': datetime.combine(fecha, time(5, 0, 0)),
            'nro_oc': nro_oc,
            'order_line': lineas,
        })

    def cargar_orden_tottus(self, partner_id):
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)
        lineas = []
        nro_oc = False

        for fila in range(1, worksheet.nrows):
            if fila == 1:
                nro_oc = worksheet.cell(fila, 0).value
                if not nro_oc:
                    raise UserError('El campo "Número de la Orden" es obligatorio en la línea número 1 del excel.')
                if isinstance(nro_oc, float):
                    nro_oc = str(int(nro_oc))
                fecha = worksheet.cell(fila, 3).value
                if not fecha:
                    raise UserError('El campo "F. Solicitada de entrega" es obligatorio en la línea número 1 del excel.')
                if type(fecha) == str:
                    fecha = dateutil.parser.parse(fecha).date()
                else:
                    fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()
            ean = worksheet.cell(fila, 4).value
            if not ean:
                raise UserError('El campo "EAN del ítem" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(ean, float):
                ean = str(int(ean))
            if len(ean) < 13:
                ean = ean.zfill(13)
            product_id = self.env['product.product'].search([('ean13', '=', ean)])
            if not product_id:
                raise UserError('No se encontró un producto con EAN13: {0}, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            if len(product_id) > 1:
                product_id = product_id.filtered(lambda o: '(AS)' in o.name)
                if len(product_id) > 1:
                    raise UserError('Se encontró más de un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                if not product_id:
                    raise UserError('No se encontró un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            precio = worksheet.cell(fila, 10).value
            if not precio:
                raise UserError(
                    'El campo "Precio Neto" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            cantidad = worksheet.cell(fila, 6).value
            if not cantidad:
                raise UserError(
                    'El campo "Cantidad Total" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            pricelist_id = partner_id.property_product_pricelist
            precio_distinto = False
            if pricelist_id:
                product_context = dict(self.env.context, partner_id=partner_id.id, date=fecha, uom=product_id.uom_id.id)
                final_price, rule_id = pricelist_id.with_context(product_context).get_product_price_rule(product_id, cantidad, partner_id)
                base_price, currency = self.env['sale.order.line'].with_context(product_context)._get_real_price_currency(product_id, rule_id, cantidad, product_id.uom_id, pricelist_id.id)
                precio_segun_lista = max(base_price, final_price)
                if precio != precio_segun_lista:
                    precio_distinto = True

            lineas.append((0, 0, {
                'product_id': product_id.id,
                'price_unit': precio,
                'product_uom_qty': cantidad,
                'precio_distinto': precio_distinto,
            }))

        self.env['sale.order'].create({
            'partner_id': partner_id.id,
            'date_order': datetime.combine(fecha, time(5, 0, 0)),
            'nro_oc': nro_oc,
            'order_line': lineas,
        })

    def cargar_orden_rappi_turbo(self):
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)
        lineas = []

        partner_id = self.env['res.partner'].search([('vat', '=', '20608144740')], limit=1)
        if not partner_id:
            partner_id = self.env['res.partner'].create({
                'name': 'MOUSTACHE BEAMS SOCIEDAD ANONIMA CERRADA',
                'vat': '20608144740',
            })

        for fila in range(1, worksheet.nrows):
            ean = worksheet.cell(fila, 4).value
            if not ean:
                raise UserError('El campo "EAN" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(ean, float):
                ean = str(int(ean))
            if isinstance(ean, str):
                if len(ean) < 13:
                    ean = ean.zfill(13)
            product_id = self.env['product.product'].search([('ean13', '=', ean)])
            if not product_id:
                raise UserError('No se encontró un producto con EAN13: {0}, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            if len(product_id) > 1:
                product_id = product_id.filtered(lambda o: '(AS)' not in o.name)
                if len(product_id) > 1:
                    raise UserError('Se encontró más de un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                if not product_id:
                    raise UserError('No se encontró un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            precio = worksheet.cell(fila, 9).value
            if not precio:
                raise UserError('El campo "COSTO_UN" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            cantidad = worksheet.cell(fila, 7).value
            if not cantidad:
                raise UserError('El campo "UNIDADES" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            fecha = worksheet.cell(fila, 11).value
            if not fecha:
                raise UserError('El campo "F_DESP" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if type(fecha) == str:
                fecha = dateutil.parser.parse(fecha).date()
            else:
                fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()

            pricelist_id = partner_id.property_product_pricelist
            precio_distinto = False
            if pricelist_id:
                product_context = dict(self.env.context, partner_id=partner_id.id, date=fecha, uom=product_id.uom_id.id)
                final_price, rule_id = pricelist_id.with_context(product_context).get_product_price_rule(product_id, cantidad, partner_id)
                base_price, currency = self.env['sale.order.line'].with_context(product_context)._get_real_price_currency(product_id, rule_id, cantidad, product_id.uom_id, pricelist_id.id)
                precio_segun_lista = max(base_price, final_price)
                if precio != precio_segun_lista:
                    precio_distinto = True

            lineas.append((0, 0, {
                'product_id': product_id.id,
                'price_unit': precio,
                'product_uom_qty': cantidad,
                'precio_distinto': precio_distinto,
            }))

        self.env['sale.order'].create({
            'partner_id': partner_id.id,
            'order_line': lineas,
        })

    def cargar_orden_individual(self):
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)
        consolidado = {}
        partner_id = self.partner_id

        for fila in range(1, worksheet.nrows):
            ean = worksheet.cell(fila, 4).value
            if not ean:
                raise UserError('El campo "EAN" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(ean, float):
                ean = str(int(ean))
            if isinstance(ean, str):
                if len(ean) < 13:
                    ean = ean.zfill(13)
            product_id = self.env['product.product'].search([('ean13', '=', ean)])
            if not product_id:
                raise UserError('No se encontró un producto con EAN13: {0}, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            if len(product_id) > 1:
                product_id = product_id.filtered(lambda o: '(AS)' not in o.name)
                if len(product_id) > 1:
                    raise UserError('Se encontró más de un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                if not product_id:
                    raise UserError('No se encontró un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            precio = worksheet.cell(fila, 9).value
            if not precio:
                raise UserError('El campo "COSTO_UN" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            cantidad = worksheet.cell(fila, 7).value
            if not cantidad:
                raise UserError('El campo "UNIDADES" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            fecha = worksheet.cell(fila, 11).value
            if not fecha:
                raise UserError('El campo "F_DESP" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if type(fecha) == str:
                fecha = dateutil.parser.parse(fecha).date()
            else:
                fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()

            pricelist_id = partner_id.property_product_pricelist
            precio_distinto = False
            if pricelist_id:
                product_context = dict(self.env.context, partner_id=partner_id.id, date=fecha, uom=product_id.uom_id.id)
                final_price, rule_id = pricelist_id.with_context(product_context).get_product_price_rule(product_id, cantidad, partner_id)
                base_price, currency = self.env['sale.order.line'].with_context(product_context)._get_real_price_currency(product_id, rule_id, cantidad, product_id.uom_id, pricelist_id.id)
                precio_segun_lista = max(base_price, final_price)
                if precio != precio_segun_lista:
                    precio_distinto = True

            tienda = worksheet.cell(fila, 1).value
            direccion = worksheet.cell(fila, 2).value

            destino_id = self.env['res.partner'].search([
                ('display_name', '=', tienda),
                ('street', '=', direccion),
            ], limit=1)
            if not destino_id:
                destino_id = self.env['res.partner'].create({
                    'name': tienda,
                    'street': direccion,
                })

            oc = worksheet.cell(fila, 12).value
            if not oc:
                raise UserError('El campo "NUM_OC" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(oc, float):
                oc = str(int(oc))

            lineas = (0, 0, {
                'product_id': product_id.id,
                'price_unit': precio,
                'product_uom_qty': cantidad,
                'precio_distinto': precio_distinto,
            })

            fecha_data = '{0}-{1}-{2} 23:00:00'.format(
                fecha.year,
                fecha.month,
                fecha.day,
            )
            if str(destino_id.id) in consolidado:
                # consolidado[str(destino_id.id)].append(lineas)
                if oc in consolidado[str(destino_id.id)]:
                    if fecha_data in consolidado[str(destino_id.id)][oc]:
                        consolidado[str(destino_id.id)][oc][fecha_data].append(lineas)
                    else:
                        consolidado[str(destino_id.id)][oc][fecha_data] = [lineas]
                else:
                    consolidado[str(destino_id.id)][oc] = {
                        fecha_data: [lineas]
                    }
            else:
                consolidado[str(destino_id.id)] = {
                    oc: {
                        fecha_data: [lineas]
                    }
                }

        for destinatario_id in consolidado:
            for oc in consolidado[destinatario_id]:
                for fch_despacho in consolidado[destinatario_id][oc]:
                    self.env['sale.order'].create({
                        'partner_id': partner_id.id,
                        'partner_shipping_id': int(destinatario_id),
                        'order_line': consolidado[destinatario_id][oc][fch_despacho],
                        'scheduled_date': datetime.strptime(fch_despacho, '%Y-%m-%d %H:%M:%S'),
                        'nro_oc': oc,
                    })

    def cargar_orden_pedidos_ya(self):
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)
        lineas = []

        partner_id = self.env['res.partner'].search([('vat', '=', '20602602941')], limit=1)
        if not partner_id:
            partner_id = self.env['res.partner'].create({
                'name': 'DELIVERY HERO DMART PERU S.A.C.',
                'vat': '20602602941',
            })

        for fila in range(1, worksheet.nrows):
            ean = worksheet.cell(fila, 7).value
            if not ean:
                raise UserError('El campo "barcode_array" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(ean, float):
                ean = str(int(ean))
            if len(ean) < 13:
                ean = ean.zfill(13)
            if len(ean) > 13:
                ean = ean[-13:]
            product_id = self.env['product.product'].search([('ean13', '=', ean)])
            if not product_id:
                raise UserError('No se encontró un producto con EAN13: {0}, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            if len(product_id) > 1:
                product_id = product_id.filtered(lambda o: '(AS)' not in o.name)
                if len(product_id) > 1:
                    raise UserError('Se encontró más de un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                if not product_id:
                    raise UserError('No se encontró un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            # if len(product_id) > 1:
            #     nombres = [s for s in product_id.mapped('name') if '(AS)' in s.upper()]
            #     if len(nombres) == 1:
            #         product_id = product_id.filtered(
            #             lambda o: o.name == nombres[0]
            #         )
            #     else:
            #         error = 'Se encontó más de 1 producto con el EAN13: {0}.'.format(ean)
            #         for product in product_id:
            #             error = '{0}\n - {1}'.format(error, product.name)
            #         raise UserError(error)
            precio = worksheet.cell(fila, 8).value
            if not precio:
                raise UserError('El campo "unit_cost" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            cantidad = worksheet.cell(fila, 11).value
            if not cantidad:
                raise UserError('El campo "ordered_qty" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            fecha = worksheet.cell(fila, 2).value
            if not fecha:
                raise UserError('El campo "po_creation_date" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if type(fecha) == str:
                fecha = dateutil.parser.parse(fecha).date()
            else:
                fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()

            pricelist_id = partner_id.property_product_pricelist
            precio_distinto = False
            if pricelist_id:
                product_context = dict(self.env.context, partner_id=partner_id.id, date=fecha, uom=product_id.uom_id.id)
                final_price, rule_id = pricelist_id.with_context(product_context).get_product_price_rule(product_id, cantidad, partner_id)
                base_price, currency = self.env['sale.order.line'].with_context(product_context)._get_real_price_currency(product_id, rule_id, cantidad, product_id.uom_id, pricelist_id.id)
                precio_segun_lista = max(base_price, final_price)
                if precio != precio_segun_lista:
                    precio_distinto = True

            lineas.append((0, 0, {
                'product_id': product_id.id,
                'price_unit': precio,
                'product_uom_qty': cantidad,
                'precio_distinto': precio_distinto,
            }))

        self.env['sale.order'].create({
            'partner_id': partner_id.id,
            'order_line': lineas,
        })

    def cargar_orden_oxxo(self):
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)
        lineas = []

        partner_id = self.env['res.partner'].search([('vat', '=', '20602743960')], limit=1)
        if not partner_id:
            partner_id = self.env['res.partner'].create({
                'name': 'CADENA DE COMERCIO PERU S.A.C.',
                'vat': '20602743960',
            })

        for fila in range(1, worksheet.nrows):
            ean = worksheet.cell(fila, 4).value
            if not ean:
                raise UserError('El campo "EAN del Ítem" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if isinstance(ean, float):
                ean = str(int(ean))
            if len(ean) < 13:
                ean = ean.zfill(13)
            if len(ean) > 13:
                ean = ean[-13:]
            product_id = self.env['product.product'].search([('ean13', '=', ean)])
            if not product_id:
                raise UserError('No se encontró un producto con EAN13: {0}, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            if len(product_id) > 1:
                product_id = product_id.filtered(lambda o: '(AS)' not in o.name)
                if len(product_id) > 1:
                    raise UserError('Se encontró más de un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
                if not product_id:
                    raise UserError('No se encontró un producto con EAN13: {0} y sin "(AS)" en el nombre, este error proviene de la línea número {1} del excel.'.format(ean, fila + 1))
            # if len(product_id) > 1:
            #     nombres = [s for s in product_id.mapped('name') if '(AS)' in s.upper()]
            #     if len(nombres) == 1:
            #         product_id = product_id.filtered(
            #             lambda o: o.name == nombres[0]
            #         )
            #     else:
            #         error = 'Se encontó más de 1 producto con el EAN13: {0}.'.format(ean)
            #         for product in product_id:
            #             error = '{0}\n - {1}'.format(error, product.name)
            #         raise UserError(error)
            precio = worksheet.cell(fila, 10).value
            if not precio:
                raise UserError('El campo "Precio Neto" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            cantidad = worksheet.cell(fila, 6).value
            if not cantidad:
                raise UserError('El campo "Cantidad Total" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            fecha = worksheet.cell(fila, 1).value
            if not fecha:
                raise UserError('El campo "F. Mínima Entrega" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if type(fecha) == str:
                fecha = dateutil.parser.parse(fecha).date()
            else:
                fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()

            pricelist_id = partner_id.property_product_pricelist
            precio_distinto = False
            if pricelist_id:
                product_context = dict(self.env.context, partner_id=partner_id.id, date=fecha, uom=product_id.uom_id.id)
                final_price, rule_id = pricelist_id.with_context(product_context).get_product_price_rule(product_id, cantidad, partner_id)
                base_price, currency = self.env['sale.order.line'].with_context(product_context)._get_real_price_currency(product_id, rule_id, cantidad, product_id.uom_id, pricelist_id.id)
                precio_segun_lista = max(base_price, final_price)
                if precio != precio_segun_lista:
                    precio_distinto = True

            lineas.append((0, 0, {
                'product_id': product_id.id,
                'price_unit': precio,
                'product_uom_qty': cantidad,
                'precio_distinto': precio_distinto,
            }))

        self.env['sale.order'].create({
            'partner_id': partner_id.id,
            'order_line': lineas,
        })
