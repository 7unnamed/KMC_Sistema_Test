# -*- coding: utf-8 -*-

from odoo import models, fields


class StockMove(models.Model):
    _inherit = 'stock.move'

    categ_id = fields.Many2one(
        comodel_name='product.category',
        related='product_id.categ_id',
        string='Categoría',
    )
    solicitante_oc = fields.Many2one(
        related='picking_id.solicitante_oc',
        string='Solicitante',
    )
    solicitante = fields.Many2one(
        related='picking_id.solicitante',
        string='Solicitado por',
    )
    aprobado_por = fields.Many2one(
        related='picking_id.aprobado_por',
        string='Solicitante',
    )
    budget_post_id = fields.Many2one(
        comodel_name='account.budget.post',
        string='Partida'
    )

    def _cron_picking_cuenta_analitica(self):
        stock_move_ids = self.search([
            ('analytic_account_id', '=', False),
            ('picking_id', '!=', False),
            ('picking_id.analytic_account_id', '!=', False),
        ])
        for stock_move_id in stock_move_ids:
            stock_move_id.analytic_account_id = stock_move_id.picking_id.analytic_account_id


# class StockMoveLine(models.Model):
#     _inherit = 'stock.move.line'

    # solicitante_oc = fields.Many2one(
    #     related='picking_id.solicitante_oc',
    #     string='Solicitante',
    # )
    # solicitante = fields.Many2one(
    #     related='picking_id.solicitante',
    #     string='Solicitado por',
    # )
    # budget_post_id = fields.Many2one(
    #     related='move_id.budget_post_id',
    #     string='Partida'
    # )

    # def _cron_move_line_cuenta_analitica(self):
    #     stock_move_line_ids = self.search([
    #         ('analytic_account_id', '=', False),
    #         ('move_id', '!=', False),
    #         ('move_id.analytic_account_id', '!=', False),
    #     ])
    #     for stock_move_line_id in stock_move_line_ids:
    #         stock_move_line_id.analytic_account_id = stock_move_line_id.move_id.analytic_account_id
