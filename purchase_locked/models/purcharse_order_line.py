from odoo import api, models, fields
from odoo.exceptions import ValidationError, UserError

class PurchaseOrderLines(models.Model):
    _inherit = "purchase.order.line"

    ppto_disponible = fields.Float( string='Presupuesto Disponible' ,store=True, compute="_compute_total_ppto")
    compra_aprobada = fields.Boolean( string='Libre' ,store=True, compute="_compute_total_ppto")

    @api.onchange('product_qty','price_unit')
    def _update_price(self):
        for line in self:
            if line.ppto_disponible >= (line.price_subtotal * line.order_id.rate_pe): 
                line.compra_aprobada= True
            else:
                line.compra_aprobada= False
                
    @api.depends('price_subtotal')
    @api.onchange('sub_partida')
    def _compute_total_ppto(self):
        try:
            for line in self:
                result = 0.00
                cuenta_analitica = line.account_analytic_id.id
                sub_partida = line.sub_partida.id
                tipo_gasto = line.tipo_gasto
                rate_pe_cab = line.order_id.rate_pe
                if line.account_analytic_id.id:
                    if line.sub_partida.id:
                        if tipo_gasto == 'regular':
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
                                (cuenta_analitica, sub_partida)
                            )
                            result = self.env.cr.fetchone()
                            if result:
                                result = result[0]
                            else:
                                result = 0.0

                        elif tipo_gasto == 'adicional':
                            self.env.cr.execute(
                                """
                                select
                                  coalesce( (l.presupuesto_adicional_soles - (l.presupuesto_adicional_soles*(l.margen_esperado/100)))- coalesce(sum(p.precio_total_soles),0),(l.presupuesto_adicional_soles ))
                                        from project_line l 
                                        left join purchase_order_line p on l.partida = p.sub_partida and l.account_analytic_id = p.account_analytic_id   and p.state in ('purchase','done') and p.tipo_gasto='adicional'
                                        where l.account_analytic_id=%s
                                            and l.partida=%s
                                group by l.presupuesto_adicional_soles,l.margen_esperado
                                """,
                                (cuenta_analitica, sub_partida)
                            )
                            result = self.env.cr.fetchone()
                            if result:
                                result = result[0]
                            else:
                                result = 0.0

                    else:
                        result = 0
                    line.ppto_disponible = result

                    if result >= (line.price_subtotal * rate_pe_cab):
                        line.compra_aprobada = True

                    else:
                        line.compra_aprobada = False
        except Exception as e:
            raise UserError("Consulta administrador: " + str(e))
