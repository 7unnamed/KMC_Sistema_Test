# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo import exceptions
import logging

_logger = logging.getLogger(__name__)


class rocker_report_archive(models.Model):
    _name = "rocker.archive"
    _description = 'Reporte Almacenado'
    name = fields.Char('Titulo', required=True)
    date_executed = fields.Datetime('Fecha de Ejecución')
    report_file = fields.Binary('Tamaño')
    file_name = fields.Char('Nombre del archivo', size=64)
