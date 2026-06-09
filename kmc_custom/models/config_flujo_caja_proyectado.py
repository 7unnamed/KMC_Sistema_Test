# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.parser

from odoo import fields, models, api
from odoo.exceptions import UserError


class ConfigFlujoProyectado(models.Model):
    _name = 'config.flujo.proyectado'

    name = fields.Char(
        string='Nombre',
        default='Configuración de formato comparativo 3 años',
    )
    saldos_ids = fields.Many2many(
        comodel_name='account.account',
        string='Saldos iniciales',
    )
    ingresos_ids = fields.Many2many(
        comodel_name='account.account',
        string='Ingresos',
    )
    egresos_planillas_id = fields.Many2many(
        comodel_name='account.account',
        string='Planilla',
    )
    egresos_taxes_id = fields.Many2many(
        comodel_name='account.account',
        string='Impuestos y Aportes',
    )
    egresos_proveedores_id = fields.Many2many(
        comodel_name='account.account',
        string='Proveedores',
    )
    egresos_obligaciones_financieras_id = fields.Many2many(
        comodel_name='account.account',
        string='Obligaciones Financieras',
    )
    egresos_otros_gastos_id = fields.Many2many(
        comodel_name='account.account',
        string='Egresos Otros Gastos',
    )
    descuento_cobranzas_ids = fields.Many2many(
        comodel_name='account.account',
        string='Descuento por Cobranzas',
    )
    financiamiento_importacion_ids = fields.Many2many(
        comodel_name='account.account',
        string='Financiamiento de importación',
    )