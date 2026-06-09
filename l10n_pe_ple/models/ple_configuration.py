# coding: utf-8

from odoo import fields, models, api


class PleConfiguration(models.Model):
    _name = "ple.configuration"
    _description = "Ple Configuration Base"

    name = fields.Char(string='Nombre')
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.company,
    )
    report_type = fields.Selection(selection=[
        ('1.1', '1.1 - Libro Caja y Bancos - Detalle de los Movimientos del Efectivo'),
        ('1.2', '1.2 - Libro Caja y Bancos - Detalle de los Movimientos de la Cuenta Corriente'),
        ('5.1', '5.1 - Libro Diario'),
        ('8.1', '8.1 - Formato de Llenado del PDT 621'),
        ('8.2', '8.2 - FORMATO DE OPERACIONES CON SUJETOS NO DOMICILIADOS'),
        ('13.1', '13.1 - Registro de Inventario Permanente Valorizado - Detalle del Inventario Valorizado'),
        ('14.1', '14.1 - Registro de Ventas e Ingresos'),
        ('balance', 'Balance de comprobación'),
    ], string='Formato PLE')
    accounts_ids = fields.Many2many(
        comodel_name='account.account',
        string='Cuentas contables',
    )
    journal_ids = fields.Many2many(
        comodel_name='account.journal',
        string='Diarios contables',
    )

    def action_create_ple_config(self, value):
        for line in self.env['res.company'].search([]):
            self.create({'company_id': line.id, 'report_type': value})
