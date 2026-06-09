# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo import exceptions
import logging

from . import rocker_connection

_logger = logging.getLogger(__name__)


class rocker_database(models.Model):
    _name = 'rocker.database'
    _description = 'Instancia'
    name = fields.Char('Titulo', required=True, default='QAS')
    _sql_constraints = [('unique_name', 'UNIQUE(name)', 'La instacia es única')]
    driver = fields.Selection(
        [('mysql', 'MySQL'), ('mariadb', 'MariaDB'), ('oracle', 'Oracle'), ('sqlserver', 'SQLServer'), ('odbc', 'ODBC'),
         ('postgresql', 'PostrgeSQL')], 'Conexión', required=True, default='postgresql')
    odbcdriver = fields.Char('ODBC', required=False, default='SQL Server')
    host = fields.Char('Servidor', required=True, default='127.0.0.1')
    port = fields.Char('Puerto', required=False, default='5432')
    database = fields.Char('SID ', required=True, default='PROD')
    user = fields.Char('Usuario', required=True, default='postgres')
    password = fields.Char('Contraseña', required=True, default='c4dc-qgfq-2ak3')

    # @api.multi
    def testconnection(self):
        _datasource = self.name
        _driver = self.driver
        _odbcdriver = self.odbcdriver
        _sid = self.database
        _database = self.database
        _host = self.host
        _port = self.port
        _user = self.user
        _password = self.password
        con = None
        _logger.info('Prueba de Conexión a ' + self.name)

        context = {}
        title = ''
        con = rocker_connection.rocker_connection.create_connection(self)
        if con:
            context['message'] = "Connexión Exitosa"
            title = 'Success'
            con.close()
        else:
            context['message'] = "Falla de Connexión"
            title = 'Error'
        view = self.env.ref('reportes_erp.rocker_popup_wizard')
        view_id = False
        return {
            'name': title,
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'rocker.popup.wizard',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'context': context,
        }