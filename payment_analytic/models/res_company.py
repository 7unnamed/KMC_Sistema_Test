# -*- coding: utf-8 -*-

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    cuenta_x_pagar_soles = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por pagar soles',
    )
    cuenta_x_pagar_dolares = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por pagar dólares',
    )
    cuenta_x_pagar_detraccion = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por pagar detracción',
    )
    cuenta_x_pagar_retencion = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por pagar retencion',
    )
    cuenta_x_pagar_5ta_cat = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por pagar 5ta cat',
    )
    cuenta_x_pagar_honorarios_soles = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por pagar honorarios soles',
    )
    cuenta_x_pagar_honorarios_dolares = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por pagar honorarios dólares',
    )
    ajuste_por_redondeo = fields.Many2one(
        comodel_name='account.account',
        string='Ajuste por redondeo',
    )
    factura_x_cobrar_soles = fields.Many2one(
        comodel_name='account.account',
        string='Factura por cobrar soles',
    )
    factura_x_cobrar_dolares = fields.Many2one(
        comodel_name='account.account',
        string='Factura por cobrar dólares',
    )
    boleta_x_cobrar_soles = fields.Many2one(
        comodel_name='account.account',
        string='Boleta por cobrar soles',
    )
    boleta_x_cobrar_dolares = fields.Many2one(
        comodel_name='account.account',
        string='Boleta por cobrar dólares',
    )
    redondeo = fields.Many2one(
        comodel_name='account.account',
        string='Redondeo',
    )
    cuenta_x_cobrar_retencion = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por cobrar retencion',
    )
    cuenta_x_pagar_percepcion = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta por cobrar retencion',
    )
