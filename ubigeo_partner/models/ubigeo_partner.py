# -*- coding: utf-8 -*-
from odoo import models, fields

class UbigeoPartner(models.Model):
    _name = 'ubigeo.partner'
    _description = 'Ubigeo Partner'

    state_id = fields.Many2one('res.country.state', string='Estado')
    city_id = fields.Many2one('res.city', string='Ciudad')
    l10n_pe_district = fields.Many2one('l10n_pe.res.city.district', string='Distrito')
    zip = fields.Char(string='Código Postal')
    nom_capital = fields.Char(string='Capital Legal')
    cod_reg_nat = fields.Integer(string='C�digo Regi�n Natural')
    region_natural = fields.Char(string='Regi�n Natural')
