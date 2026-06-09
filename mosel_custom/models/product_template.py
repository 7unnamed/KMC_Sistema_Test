# -*- coding: utf-8 -*-

import pytz
import math

from dateutil.relativedelta import relativedelta
from datetime import datetime

from odoo import api, fields, models
from odoo.exceptions import UserError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    logistica_categ_id = fields.Many2one(
        comodel_name='product.category',
        string='Categoría logística',
    )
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

    def copiar_cat(self):
        product_ids = self.search([
            ('categ_id', '!=', False),
        ])
        for product_id in product_ids:
            product_id.logistica_categ_id = product_id.categ_id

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