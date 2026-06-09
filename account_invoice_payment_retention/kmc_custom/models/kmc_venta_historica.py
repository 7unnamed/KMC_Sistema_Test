# -*- coding: utf-8 -*-

from odoo import api, models, fields


class KMCVentaHistorica(models.Model):
    _name = 'kmc.venta.historica'

    comprobante = fields.Char(string='Comprobante')
    fecha = fields.Date(string='Fecha')
    fecha_vencimiento = fields.Date(string='Fecha vencimiento')
    tipo_comprobante = fields.Char(string='Tipo comprobante')
    serie_comprobante = fields.Char(string='Serie')
    numero_comprobante = fields.Char(string='Número')
    tipo_documento = fields.Char(string='Tipo documento')
    numero_documento = fields.Char(string='Número documento')
    nombre = fields.Char(string='Nombre')
    exportacion = fields.Float(string='Exportación')
    base_imponible = fields.Float(string='Base imponible')
    exonerada = fields.Float(string='Exonerada')
    inafecta = fields.Float(string='Inafecta')
    isc = fields.Float(string='ISC')
    igv = fields.Float(string='IGV')
    icbp = fields.Float(string='ICBP')
    otro_tributo = fields.Float(string='Otros tributos')
    total = fields.Float(string='Total')
    base_ref = fields.Float(string='Base ref.')
    tipo_cambio = fields.Float(string='T. cambio')
    t_extranjera = fields.Float(string='T. extranjera')
    fch_original = fields.Date(string='Fecha original')
    tipo_original = fields.Char(string='Tipo original')
    serie_original = fields.Char(string='Serie original')
    pago_original = fields.Char(string='Pago original')
