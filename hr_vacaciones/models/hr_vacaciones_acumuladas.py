# -*- coding: utf-8 -*-

from odoo import api, fields, models
from datetime import datetime

from odoo.exceptions import UserError, ValidationError
import time
import babel


class HrVacacionesAcumulada(models.Model):
    _name = 'hr.vacaciones.acumulada'
    _description = 'Vacaciones acumuladas'

    periodo = fields.Char(string='PERIODO', compute="_get_days")
    name = fields.Char(string='REFERENCIA',compute="_get_days")   
    colaborador = fields.Many2one('hr.employee', string='COLABORADOR', required=True)
    fecha_inicio = fields.Date(string='F.INICIO', required=True, help="Inicio")
    fecha_fin = fields.Date(string='F.TERMINO', help="Fin")
    meses_goce = fields.Float(string='MESES', compute="_get_days")
    dias_goce = fields.Float(string='CORR', compute="_get_days") 
    pagado = fields.Float(string='TOMADAS')
    pendiente = fields.Float(string='PENDIENTES')

    _sql_constraints = [
        ('periodo_unico', 'unique(periodo, colaborador)', 'Ya tiene registro de un periodo')
    ]

    # @api.depends('fecha_inicio', 'fecha_fin')
    # @api.onchange('fecha_inicio')
    # def _get_days(self):
    #     for recd in self:
    #         if recd.fecha_inicio and recd.fecha_fin:
    #             if recd.fecha_inicio > recd.fecha_fin:
    #                 raise ValidationError('La fecha de inicio debe ser anterior a la fecha de finalización')
    #     for sheet in self:
    #         if sheet.fecha_inicio and sheet.fecha_fin:
    #           diff = sheet.fecha_fin - sheet.fecha_inicio
    #           sheet.dias_goce = diff.days
    #           sheet.meses_goce = diff.months
    #           inicio = sheet.fecha_inicio.strftime("%d-%m-%Y")
    #           fin = sheet.fecha_fin.strftime("%d-%m-%Y")
    #           sheet.name=str(inicio).replace("-", "/") + ' / ' +str(fin).replace("-", "/")
    #           ttyme = datetime.fromtimestamp(time.mktime(time.strptime(str(sheet.fecha_inicio), "%Y-%m-%d")))
    #           locale = self.env.context.get('lang') or 'es_PE'
    #           sheet.periodo = 'PERIODO - '+ tools.ustr(babel.dates.format_date(date=ttyme, format='y', locale=locale)).upper()

