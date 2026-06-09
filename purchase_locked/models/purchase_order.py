# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    @api.model
    def create(self, vals):
        if 'tipo_gasto' in vals and vals['tipo_gasto'] == 'regular':
            if 'order_line' in vals:
                budgets = {}
                for line in vals['order_line']:
                    if 'sub_partida' in line[2] and line[2]['sub_partida'] and 'account_analytic_id' in line[2] and line[2]['account_analytic_id']:
                        if line[2]['sub_partida'] not in budgets:
                            self.env.cr.execute(
                                """
                                select
                                  coalesce( (l.presupuesto_soles - (l.presupuesto_soles*(l.margen_esperado/100)))- coalesce(sum(p.precio_total_soles),0),(l.presupuesto_soles ))
                                        from project_line l 
                                        left join purchase_order_line p on l.partida = p.sub_partida and l.account_analytic_id = p.account_analytic_id   and p.state in ('purchase','done') and p.tipo_gasto='regular'
                                        where l.account_analytic_id=%s
                                            and l.partida=%s
                                group by l.presupuesto_soles,l.margen_esperado
                                """,
                                (line[2]['account_analytic_id'], line[2]['sub_partida'])
                            )
                            disponible = self.env.cr.fetchone()[0] or 0.0
                            budgets[line[2]['sub_partida']] = {
                                'total': line[2]['product_qty'] * line[2]['price_unit'],
                                'disponible': disponible,
                            }
                        else:
                            budgets[line[2]['sub_partida']]['total'] += line[2]['product_qty'] * line[2]['price_unit']
                if budgets:
                    budget_ids = self.env['account.budget.post'].browse(budgets.keys())
                    for budget_id in budget_ids:
                        disponible = budgets[budget_id.id]['disponible']
                        total = budgets[budget_id.id]['total']
                        if total > disponible:
                            raise UserError("El monto de compra para la Partida: [{0}]{1}, excede el presupuesto "
                                            "disponible de: {2} ".format(budget_id.code, budget_id.name, disponible))
        res = super(PurchaseOrder, self).create(vals)
        return res

    def write(self, vals):
        res = super(PurchaseOrder, self).write(vals)
        self.revisar_presupuesto()
        return res

    def revisar_presupuesto(self):
        for order in self:
            if order.tipo_gasto == 'regular':
                budget_ids = order.order_line.mapped('sub_partida')
                for budget_id in budget_ids:
                    line_ids = order.order_line.filtered(lambda x: x.sub_partida == budget_id)
                    disponible = line_ids[0].ppto_disponible
                    total = sum(line_ids.mapped('price_subtotal'))
                    if total > disponible:
                        raise UserError("El monto de compra para la Partida: [{0}]{1}, excede el presupuesto "
                                        "disponible de: {2} ".format(budget_id.code, budget_id.name, disponible))
