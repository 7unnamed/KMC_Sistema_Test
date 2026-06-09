# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.osv import expression

class Catalog01(models.Model):
    _name = "l10n_pe_edi.catalog.01"
    _description = 'Codigos - Tipo de documentos Catalogo 01'
    _inherit = 'l10n_pe_edi.catalog.tmpl'
    _rec_name='name'

    code = fields.Char(string='Codigo', size=8, required=True)
    name = fields.Char(string='Nombre', required=True)


class Catalog08(models.Model):
    _name = "l10n_pe_edi.tab.08"
    _description = 'Codigos - Libro o Registros'
    _inherit = 'l10n_pe_edi.catalog.tmpl'
    _rec_name='name'

    code = fields.Char(string='Codigo', size=8, required=True)
    name = fields.Char(string='Nombre', required=True)


class AccountMove(models.Model): 
    _inherit = "account.move"
  
    tipo_documento_compra = fields.Many2one("l10n_pe_edi.catalog.01", string="Tipo Doc.Compra")


class AccountJournal(models.Model): 
    _inherit = "account.journal"
  
    tipo_registros = fields.Many2one("l10n_pe_edi.tab.08", string="Tipo Registro")