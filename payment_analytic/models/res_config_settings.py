# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    cuenta_x_pagar_soles = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_pagar_soles",
        string='Cuenta por pagar soles',
        readonly=False,
    )
    cuenta_x_pagar_dolares = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_pagar_dolares",
        string='Cuenta por pagar dólares',
        readonly=False,
    )
    cuenta_x_pagar_detraccion = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_pagar_detraccion",
        string='Cuenta por pagar detracción',
        readonly=False,
    )
    cuenta_x_pagar_retencion = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_pagar_retencion",
        string='Cuenta por pagar retencion',
        readonly=False,
    )
    cuenta_x_pagar_percepcion = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_pagar_percepcion",
        string='Cuenta por pagar percepcion',
        readonly=False,
    )
    cuenta_x_pagar_5ta_cat = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_pagar_5ta_cat",
        string='Cuenta por pagar 5ta cat',
        readonly=False,
    )
    cuenta_x_pagar_honorarios_soles = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_pagar_honorarios_soles",
        string='Cuenta por pagar honorarios soles',
        readonly=False,
    )
    cuenta_x_pagar_honorarios_dolares = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_pagar_honorarios_dolares",
        string='Cuenta por pagar honorarios dólares',
        readonly=False,
    )
    ajuste_por_redondeo = fields.Many2one(
        comodel_name='account.account',
        related="company_id.ajuste_por_redondeo",
        string='Ajuste por redondeo',
        readonly=False,
    )
    factura_x_cobrar_soles = fields.Many2one(
        comodel_name='account.account',
        related="company_id.factura_x_cobrar_soles",
        string='Factura por cobrar soles',
        readonly=False,
    )
    factura_x_cobrar_dolares = fields.Many2one(
        comodel_name='account.account',
        related="company_id.factura_x_cobrar_dolares",
        string='Factura por cobrar dólares',
        readonly=False,
    )
    boleta_x_cobrar_soles = fields.Many2one(
        comodel_name='account.account',
        related="company_id.boleta_x_cobrar_soles",
        string='Boleta por cobrar soles',
        readonly=False,
    )
    boleta_x_cobrar_dolares = fields.Many2one(
        comodel_name='account.account',
        related="company_id.boleta_x_cobrar_dolares",
        string='Boleta por cobrar dólares',
        readonly=False,
    )
    cuenta_x_cobrar_retencion = fields.Many2one(
        comodel_name='account.account',
        related="company_id.cuenta_x_cobrar_retencion",
        string='Cuenta por cobrar retencion',
        readonly=False,
    )
    redondeo = fields.Many2one(
        comodel_name='account.account',
        related="company_id.redondeo",
        string='Redondeo',
        readonly=False,
    )
