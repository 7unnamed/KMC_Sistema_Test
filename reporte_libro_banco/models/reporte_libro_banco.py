from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class ReporteEstadoOC(models.Model):
    _name = 'reporte.libro.banco'
    _description = 'Reporte Estado Ventas'
    _order = "fecha desc"
    _rec_name = 'documento'
    _auto = False

    correlativo = fields.Char('CORRELATIVO')
    fecha = fields.Date('FECHA')
    diario = fields.Char('DIARIO')
    proveedor_cliente = fields.Char('PROVEEDOR/CLIENTE')
    documento = fields.Char('DOCUMENTO')
    oc_so = fields.Char('NRO OC/SO')
    centro_costo = fields.Char('CENTRO DE COSTO')
    cargo = fields.Float('CARGO')
    operacion = fields.Char('OPERACIÓN')
    nota = fields.Char('COMENTARIO')

    def init(self):
        """ Event Question main report """
        tools.drop_view_if_exists(self._cr, 'reporte_libro_banco')
        self._cr.execute("""
            CREATE VIEW reporte_libro_banco AS (
                with libro_diario as (
                    select  
                        p.id,
                        p.nota,
                        a.name recibo,
                        p.nro_operacion operacion,
                        COALESCE ((d.name ||'-'|| b.acc_number),'EFECTIVO') cargo,
                        a.date fecha_programada,
                        c.name razon_social,    
                        an.name centro_de_costo,
                        a.ref nro_factura,
                        o.name oc,
                        (p.amount * -1) monto_a_pagar
                    from
                        account_payment p 
                    left join account_move a on a.id = p.move_id
                    inner join res_currency m on p.currency_id = m.id
                    inner join account_journal d on d.id = a.journal_id
                    left join purchase_order o on p.nro_orden_compra = o.id
                    left join account_analytic_account an on p.account_analytic_id = an.id
                    left join res_partner_bank b on d.bank_account_id = b.id
                    left join res_partner c on p.partner_id= c.id
                    where
                        p.partner_type='supplier' and
                        p.estado_pago in ('conciliad_bn','conciliado') 
                                                        
                    union all
                           
                    select
                        p.id,
                        p.nota,
                        a.name recibo, 'Detracción' operacion,
                            COALESCE ((d.name ||'-'|| b.acc_number),'EFECTIVO') cargo,
                                                            a.date fecha_programada,
                                                            c.name razon_social,    
                                                            an.name centro_de_costo,
                                                            a.ref nro_factura,
                                                            o.name oc,
                                                            (p.detraccion * -1) monto_a_pagar
                                                        from account_payment p 
                                                        left join account_move a on a.id = p.move_id
                                                        inner join res_currency m on p.currency_id = m.id
                                                        inner join account_journal d on d.name = 'BANCO DE CREDITO DEL PERU - 1942043931066'
                                                        left join purchase_order o on p.nro_orden_compra = o.id
                                                        left join account_analytic_account an on p.account_analytic_id = an.id
                                                        left join res_partner_bank b on d.bank_account_id = b.id
                                                        left join res_partner c on p.partner_id= c.id
                                                        where p.partner_type='supplier'
                                                        and p.detraccion >0
                                                        and p.estado_pago in ('conciliad_bn')  

                    union all

                    select
                        p.id,
                        p.nota,
                        a.name recibo, p.nro_operacion operacion,
                            COALESCE ((d.name ||'-'|| b.acc_number),'EFECTIVO') cargo,
                                                            a.date fecha_programada,
                                                            c.name razon_social,    
                                                            an.name centro_de_costo,
                                                            a.name nro_factura,
                                                            a.ref oc,
                                                            p.amount monto_a_pagar
                                                        from account_payment p 
                                                        left join account_move a on a.id = p.move_id and not a.state in ('draft','cancel')
                                                        inner join res_currency m on p.currency_id = m.id
                                                        inner join account_journal d on d.id = a.journal_id
                                                        left join account_analytic_account an on p.account_analytic_id = an.id
                                                        left join res_partner_bank b on d.bank_account_id = b.id
                                                        left join res_partner c on p.partner_id= c.id
                                                        where  p.partner_type!='supplier'
                                                        

                            )
                    select
                        ROW_NUMBER () OVER (ORDER BY p.id)id,
                        p.recibo correlativo,
                            p.fecha_programada fecha,
                            p.cargo diario,
                            p.razon_social proveedor_cliente,
                            p.nro_factura documento,
                            p.oc oc_so,
                            p.centro_de_costo centro_costo,
                            p.monto_a_pagar cargo,
                            p.operacion operacion,
                            p.nota
                    from
                        libro_diario p
                    group by 
                                p.recibo,
                                p.id,
                                p.fecha_programada,
                                p.cargo ,
                                p.razon_social ,
                                p.nro_factura ,
                                p.oc ,
                                p.centro_de_costo ,
                                p.monto_a_pagar ,
                                p.operacion,
                                p.nota
                            order by p.fecha_programada desc
        )""")
