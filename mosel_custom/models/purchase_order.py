# -*- coding: utf-8 -*-

from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    @api.depends("order_line.account_analytic_id")
    def _compute_analytic_account(self):
        for rec in self:
            account = rec.mapped("order_line.account_analytic_id")
            if len(account) == 1:
                rec.account_analytic_id = account
            else:
                rec.account_analytic_id = False

    @api.depends("order_line.account_analytic_id")
    def _compute_analytic_account(self):
        for rec in self:
            account = rec.mapped("order_line.account_analytic_id")
            if len(account) == 1:
                rec.account_analytic_id = account
            else:
                rec.account_analytic_id = False

    def _inverse_analytic_account(self):
        for rec in self:
            if rec.account_analytic_id:
                for line in rec.order_line:
                    line.account_analytic_id = rec.account_analytic_id

    picking_type_id = fields.Many2one(default=False)
    account_analytic_id = fields.Many2one(
        "account.analytic.account",
        string="Centro de Costo",
        compute="_compute_analytic_account",
        inverse="_inverse_analytic_account",
        store=True
    )
    tipo_compra = fields.Selection([('servicios', 'Servicios'), ('materiales', 'Materiales'), ('efectivo', 'Efectivo')],
                                   string='Tipo de Compra')
    tipo_gasto = fields.Selection([('regular', 'Regular'), ('adicional', 'Adicional'), ('reproceso', 'Reproceso')],
                                  string='Tipo Costo', copy=False, index=True, default='regular')
    oc_cerrada = fields.Boolean(string="Cerrado?")
    entrega_en_obra = fields.Boolean(string="Entrega en Obra?")
    qty_to_receive = fields.Float(string="Por Recibir", compute="_compute_qty_recibido", store=True)
    recibido_almacen = fields.Boolean(string="Recibido")
    mosel_aprobado_por_id = fields.Many2one(
        comodel_name='res.users',
        string='Aprobado por',
    )

    @api.model
    def _get_picking_type(self, company_id):
        picking_type = self.env['stock.picking.type'].search([
            ('code', '=', 'incoming'),
            ('warehouse_id.company_id', '=', company_id)
        ])
        if not picking_type:
            picking_type = self.env['stock.picking.type'].search([
                ('code', '=', 'incoming'),
                ('warehouse_id', '=', False)
            ])
        if not self.picking_type_id:
            return False
        return picking_type[:1]


class PurchaseOrderLines(models.Model):
    _inherit = "purchase.order.line"

    tipo_gasto = fields.Selection([('regular', 'Regular'), ('adicional', 'Adicional'), ('reproceso', 'Reproceso')],
                                  store=True, compute="_compute_tipo_gasto")
    sub_partida = fields.Many2one('account.budget.post', 'Partida')
    tipo_producto = fields.Selection([('consu', 'Consumible'), ('service', 'Servicio'), ('product', 'Almacenable')],
                                     string="Tipo", related="product_id.type")
    rate_pe = fields.Float(string='Tipo de Cambio', store=True, compute="_compute_rate_pe")
    precio_total_soles = fields.Float(string='Total Soles', store=True, compute="_compute_rate_pe")

    @api.depends("order_id.tipo_gasto")
    def _compute_tipo_gasto(self):
        for rec in self:
            compras_cab = rec.order_id.tipo_gasto
            rec.tipo_gasto = compras_cab

    @api.depends("order_id.rate_pe")
    def _compute_rate_pe(self):
        for rec in self:
            rate_pe_cab = rec.order_id.rate_pe
            rec.rate_pe = rate_pe_cab
            rec.precio_total_soles = (rec.price_subtotal * rate_pe_cab)