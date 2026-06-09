# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import Warning, UserError

class ResPartner(models.Model):
    _inherit = 'res.partner'

    license = fields.Char(string="Brevete")

class L10n_latamIdentificationType(models.Model):
    _inherit = 'l10n_latam.identification.type'

    LISTA_BREVETE = [('1','DNI'),('4','CARNET DE EXTRANJERIA'),('7','PASAPORTE'),('A','CÉDULA DIPLOMATICA')]
    tipo_brevete = fields.Selection(string='Tipo Brevete', selection=LISTA_BREVETE,store=True, default='1')

