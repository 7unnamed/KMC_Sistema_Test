# -*- coding: utf-8 -*-

from odoo import fields, models, api
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    solicitante_oc = fields.Many2one(
        comodel_name='res.users',
        string='Solicitante',
    )
    aprobado_por = fields.Many2one(
        comodel_name='res.partner',
        string='Aprobado por',
    )
    solicitante = fields.Many2one(
        comodel_name='res.partner',
        string='Solicitado por',
    )
    incoming = fields.Selection([
        ('incoming1', 'Ingreso de mercadería por compra'),
        ('incoming2', 'Ingreso de mercadería por compra con despacho directo desde proveedor a obra'),
        ('incoming3', 'Ingreso de materiales o insumos'),
        ('incoming4', 'Ingreso de activos fijos'),
        ('incoming5', 'Ingreso de muebles de clientes'),
        ('incoming6', 'Ingreso de muebles reciclados')
    ], string='Tipos de Ingreso')
    internal = fields.Selection(
        selection=[
            ('internal1', 'Transferencia de Almacén a obra'),
            ('internal2', 'Retorno de materiales no consumidos de obra'),
            ('internal3', 'Transferencia de insumos'),
            # ('internal4', 'Salida de herramientas'),
            # ('internal5', 'Ingreso de herramientas'),
            # ('internal6', 'Retorno de herramientas'),
            # ('internal7', 'Salida de materiales')
        ],
        string='Tipo de Transferencia Interna',
        ondelete={
            'internal4': 'cascade',
            'internal5': 'cascade',
            'internal6': 'cascade',
            'internal7': 'cascade',
        }
    )
    outgoing = fields.Selection([
        ('outgoing1', 'Despacho de materiales para consumo en obra'),
        ('outgoing2', 'Despacho de productos terminados'),
        ('outgoing3', 'Despacho de muebles de clientes (sin transformación)'),
        ('outgoing4', 'Baja o eliminación de productos'),
        ('outgoing5', 'Despacho de materiales por consumo')
    ], string='Tipo de Despacho')
    entrega_en_obra = fields.Boolean(string="Entrega en Obra?")
    analytic_account_id = fields.Many2one(
        comodel_name="account.analytic.account",
        # store=True,
        string="Centro de Costo",
        # compute="_compute_analytic_account",
        # inverse="_inverse_analytic_account",
    )

    @api.onchange('analytic_account_id')
    def _onchange_analytic_account_id(self):
        if self.analytic_account_id:
            self.move_ids_without_package.analytic_account_id = self.analytic_account_id
            self.move_line_ids_without_package.analytic_account_id = self.analytic_account_id

    def button_validate(self):
        self._onchange_analytic_account_id()
        return super(StockPicking, self).button_validate()

    # @api.depends("move_lines.analytic_account_id")
    # def _compute_analytic_account(self):
    #     for rec in self:
    #         stock_move = rec.mapped("move_lines.analytic_account_id")
    #         if len(stock_move) == 1:
    #             rec.analytic_account_id = stock_move
    #         else:
    #             rec.analytic_account_id = False
    #
    # def _inverse_analytic_account(self):
    #     for rec in self:
    #         if rec.analytic_account_id:
    #             for line in rec.move_lines:
    #                 line.analytic_account_id = rec.analytic_account_id

    @api.onchange('analytic_account_id')
    def _carga_note(self):
        for rec in self:
            rec.note = rec.analytic_account_id.name

    @api.onchange('origin')
    def _traer_data_oc(self):
        try:
            purchase_order = self.env['purchase.order']
            sale_order = self.env['sale.order']
            for guia in self:
                origen = guia.origin
                purchase_order = purchase_order.search([['name', '=', origen]])
                sale_order = sale_order.search([['name', '=', origen]])
                if origen:
                    if origen[0:1] == 'P':
                        guia.analytic_account_id = purchase_order.mapped("account_analytic_id")
                        guia.move_line_ids_without_package.analytic_account_id = purchase_order.mapped(
                            "account_analytic_id")
                        guia.move_lines.analytic_account_id = purchase_order.mapped("account_analytic_id")
                        guia.solicitante_oc = purchase_order.mapped("solicitante_oc")
                        guia.entrega_en_obra = purchase_order.entrega_en_obra
                    elif origen[0:1] == 'S':
                        guia.analytic_account_id = sale_order.mapped("analytic_account_id")
                        guia.move_line_ids_without_package.analytic_account_id = sale_order.mapped(
                            "analytic_account_id")
                        guia.move_lines.analytic_account_id = sale_order.mapped("analytic_account_id")
                        guia.solicitante_oc = sale_order.mapped("user_id")

        except Exception as e:
            raise UserError("Consulte con el administrador del sistema Error:" + str(e))

    # TODO: CORREGIR CAMPO not_reserved xq lo calcula mal
    # @api.model_create_multi
    # def create(self, vals_list):
    #     for vals in vals_list:
    #         picking_id = self.new(vals)
    #         if picking_id.picking_type_id.code == 'internal':
    #             for line in picking_id.move_ids_without_package:
    #                 if line.not_reserved <= 0:
    #                     raise UserError('No se puede grabar esta transferencia porque hay lineas de productos que no cuentan con stock.')
    #     res = super(StockPicking, self).create(vals_list)
    #     res._inverse_analytic_account()
    #     return res
    #
    # def write(self, vals):
    #     res = super(StockPicking, self).write(vals)
    #     if self.picking_type_id.code == 'internal':
    #         for line in self.move_ids_without_package:
    #             if not line.not_reserved:
    #                 raise UserError('No se puede grabar esta transferencia porque hay lineas de productos que no cuentan con stock.')
    #     return res

    def limpiar_reservas(self):
        quants = self.env["stock.quant"].search([
            ('product_id', 'in', self.move_ids_without_package.mapped('product_id').ids),
        ])
        move_line_ids = []
        for quant in quants:
            move_lines = self.env["stock.move.line"].search(
                [
                    ("product_id", "=", quant.product_id.id),
                    ("location_id", "=", quant.location_id.id),
                    ("lot_id", "=", quant.lot_id.id),
                    ("package_id", "=", quant.package_id.id),
                    ("owner_id", "=", quant.owner_id.id),
                    ("product_qty", "!=", 0),
                ]
            )

            move_line_ids += move_lines.ids
            reserved_on_move_lines = sum(move_lines.mapped("product_qty"))

            if quant.location_id.should_bypass_reservation():
                if quant.reserved_quantity != 0:
                    quant.sudo().write({"reserved_quantity": 0})
            else:
                if quant.reserved_quantity == 0:
                    if move_lines:
                        move_lines.with_context(bypass_reservation_update=True).write(
                            {"product_uom_qty": 0}
                        )
                elif quant.reserved_quantity < 0:
                    quant.sudo().write({"reserved_quantity": 0})
                    if move_lines:
                        move_lines.with_context(bypass_reservation_update=True).write(
                            {"product_uom_qty": 0}
                        )
                else:
                    if reserved_on_move_lines != quant.reserved_quantity:
                        move_lines.with_context(bypass_reservation_update=True).write(
                            {"product_uom_qty": 0}
                        )
                        quant.sudo().write({"reserved_quantity": 0})
                    else:
                        if any(move_line.product_qty < 0 for move_line in move_lines):
                            move_lines.with_context(bypass_reservation_update=True).write(
                                {"product_uom_qty": 0}
                            )
                            quant.sudo().write({"reserved_quantity": 0})

        move_lines_to_unreserve = []

        for move_line in self.move_line_ids_without_package:
            if not move_line.location_id.should_bypass_reservation():
                move_lines_to_unreserve.append(move_line.id)

        if len(move_lines_to_unreserve) > 1:
            self.env.cr.execute(
                """ 
                    UPDATE stock_move_line SET product_uom_qty = 0, product_qty = 0 WHERE id in %s ;
                """
                % (tuple(move_lines_to_unreserve),)
            )
        elif len(move_lines_to_unreserve) == 1:
            self.env.cr.execute(
                """ 
                UPDATE stock_move_line SET product_uom_qty = 0, product_qty = 0 WHERE id = %s ;
                """
                % (move_lines_to_unreserve[0])
            )

    def forzar_cancelacion(self):
        self.limpiar_reservas()
        self.action_cancel()

    def forzar_validacion(self):
        self.limpiar_reservas()
        for line in self.move_line_ids_without_package:
            line.qty_done = line.move_id.availability
        self.button_validate()
