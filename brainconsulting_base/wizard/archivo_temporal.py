# -*- coding: utf-8 -*-

from odoo import fields, models


class ArchivoTemporal(models.TransientModel):
    _name = "archivo.temporal"

    filecontent = fields.Binary(string='Archivo')
