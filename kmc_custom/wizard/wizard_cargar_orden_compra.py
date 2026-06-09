# -*- coding: utf-8 -*-

import dateutil.parser
import base64
import xlrd

from datetime import time, datetime

from odoo import api, models, fields
from odoo.exceptions import UserError


class WizardCargarOrdenCompra(models.TransientModel):
    _name = "wizard.cargar.orden.compra"

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def cargar_orden(self):
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')

        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        partner_id = self.env['res.partner']
        tipo = ''
        lineas = []
        for fila in range(1, worksheet.nrows):
            product_id = self.env['product.product']

            # Proveedor
            proveedor = worksheet.cell(fila, 0).value
            if fila == 1 and not proveedor:
                raise UserError('El campo "PROVEEDOR" es obligatorio en la línea número {0} '
                                'del excel.'.format(fila + 1))
            if proveedor:
                if fila != 1:
                    self.crear_orden_compra(partner_id, tipo, lineas)
                proveedor = ' '.join(proveedor.split())
                partner_id = self.env['res.partner'].search([
                    ('name', '=ilike', proveedor),
                    ('is_company', '=', True),
                ], limit=1)
                if not partner_id:
                    partner_id = self.env['res.partner'].create({
                        'name': proveedor,
                        'is_company': True,
                    })

                # Tipo de orden de compra
                tipo = worksheet.cell(fila, 1).value
                if not tipo:
                    raise UserError('El campo "TIPO DE COMPRA" es obligatorio en la línea número {0} '
                                    'del excel.'.format(fila + 1))
                tipo = ' '.join(tipo.split()).lower().replace('ó', 'o')
                if tipo not in ['importacion', 'local']:
                    raise UserError('El tipo de compra {0} no está permitido.\nLas opciones permitidas son: "IMPORTACION" y "LOCAL".\n'
                                    'El error proviene de la línea {1} del excel.'.format(tipo, fila + 1))
                lineas = []

            # Producto
            producto = worksheet.cell(fila, 2).value
            if isinstance(producto, float):
                producto = str(int(producto))
            producto = ' '.join(producto.split())
            if tipo == 'local':
                supplierinfo_id = self.env['product.supplierinfo'].search([
                    ('product_name', '=', producto),
                    ('name', '=', partner_id.id),
                    ('product_tmpl_id.active', '=', True),
                ], limit=1)
                if supplierinfo_id:
                    product_id = supplierinfo_id.product_id
                    if not product_id:
                        product_id = self.env['product.product'].search([
                            ('product_tmpl_id', '=', supplierinfo_id.product_tmpl_id.id),
                        ], limit=1)
            else:
                supplierinfo_id = self.env['product.supplierinfo'].search([
                    ('product_code', '=', producto),
                    ('name', '=', partner_id.id),
                    ('product_tmpl_id.active', '=', True),
                ], limit=1)
                if supplierinfo_id:
                    product_id = supplierinfo_id.product_id
                    if not product_id:
                        product_id = self.env['product.product'].search([
                            ('product_tmpl_id', '=', supplierinfo_id.product_tmpl_id.id),
                        ], limit=1)
            if not product_id:
                raise UserError('No se encontró el producto {0}.\n'
                                'El error proviene de la línea {1} del excel.'.format(producto, fila + 1))

            # Cantidad
            cantidad = worksheet.cell(fila, 3).value
            if not cantidad:
                raise UserError('El campo "CANTIDAD" es obligatorio en la línea número {0} '
                                'del excel.'.format(fila + 1))
            # if not tipo:
            #     raise UserError('Error: No se encontró el tipo de compra.')
            # if tipo == 'importacion':
            if not product_id.case:
                raise UserError('No se ha configurado la cantidad de "Case Pack" para el producto {0}'.format(product_id.name))
            else:
                cantidad = cantidad * product_id.case

            # Precio
            precio = worksheet.cell(fila, 4).value
            if not precio:
                raise UserError('El campo "PRECIO UNITARIO" es obligatorio en la línea número {0} '
                                'del excel.'.format(fila + 1))
            # if tipo == 'importacion':
            precio = precio / product_id.case

            data = {
                'product_id': product_id.id,
                'product_qty': cantidad,
                'price_unit': precio,
                'ean13': product_id.ean13,
            }
            if tipo == 'importacion':
                data['cod_proveedor'] = producto
            lineas.append((0, 0, data))
        self.crear_orden_compra(partner_id, tipo, lineas)

    def crear_orden_compra(self, partner_id, tipo, lineas):
        self.env['purchase.order'].create({
            'partner_id': partner_id.id,
            'tipo_compra_kmc': tipo,
            'order_line': lineas,
            'currency_id': self.env.ref('base.PEN').id if tipo == 'local' else self.env.ref('base.USD').id,
        })
