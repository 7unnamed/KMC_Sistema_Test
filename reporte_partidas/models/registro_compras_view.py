from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class ProjectProjectView(models.Model):
    _name = 'reporte.partidas'
    _description = "Reporte por partidas"
    _rec_name = 'partida'
    _auto = False

    nro_oc = fields.Char(string='Nro OC', readonly = True)
    tipo_compra = fields.Char(string='Tipo OC', readonly = True)
    tipo_costo = fields.Char(string='Tipo Costo', readonly = True)
    fecha = fields.Date(string='Fecha', readonly = True)
    solicitado = fields.Char(string='Solicitado', readonly = True)
    socio = fields.Char(string='Socio', readonly = True)
    partida = fields.Char(string='Partida', readonly = True)
    servicio = fields.Char(string='Servicio', readonly = True)
    subpartida = fields.Char(string='Subpartida', readonly = True)
    um = fields.Char(string='U/M', readonly = True)
    cant = fields.Float(string='Cant', readonly = True)
    pu_soles = fields.Float(string='P/UNIT S/.', readonly = True)
    pu_dolares = fields.Float(string='P/UNIT $.', readonly = True)
    subtotal_soles = fields.Float(string='Subtotal S/.', readonly = True)
    subtotal_dolares = fields.Float(string='Subtotal $.', readonly = True)
    total_soles = fields.Float(string='Total S/.', readonly = True)
    total_dolares = fields.Float(string='Total $.', readonly = True)



    def init(self):
        tools.drop_view_if_exists(self._cr, 'reporte_partidas')
        self._cr.execute(""" CREATE VIEW reporte_partidas AS (
   with data as ( select 
                    c.id,
                    c.name nro_oc,
                    upper(c.tipo_compra)tipo_compra,
                    upper(c.tipo_gasto)tipo_costo,
                    date_trunc ('day',c.date_order) fecha,
                    upper(u1.name) solicitado,
                    p.name socio,
                    a.name partida,
                    upper(l.name) servicio,
                    pp.code subpartida,
                    upper(um.name)um,
                    l.product_qty cant,
                    case when m.name ='PEN' then l.price_unit else 0 end pu_soles,
                    case when m.name ='USD' then l.price_unit else 0 end pu_dolares,
                    case when m.name ='PEN' then l.price_subtotal else 0 end subtotal_soles,
                    case when m.name ='USD' then l.price_subtotal else 0 end subtotal_dolares,
                    case when m.name ='PEN' then l.price_total else 0 end total_soles,
                    case when m.name ='USD' then l.price_total else 0 end total_dolares
                    from purchase_order c 
                    join purchase_order_line l on c.id=l.order_id
                    join res_currency m on m.id = c.currency_id
                    join res_users u on c.user_id=u.id
                    join res_partner u1 on u1.id = u.partner_id
                    join res_partner p on p.id = c.partner_id
                    join account_analytic_account a on c.account_analytic_id = a.id
                    join account_budget_post pp on l.sub_partida = pp.id
                    join uom_uom um on um.id = l.product_uom
                    where  c.state in ('purchase','done')
                    )
            select  ROW_NUMBER () OVER (ORDER BY id)id,
             nro_oc,
            tipo_compra,
            tipo_costo,
            fecha,
            solicitado,
            socio,
            partida,
            servicio,
            subpartida,
            um,
            cant,
            pu_soles,
            pu_dolares,
            subtotal_soles,
            subtotal_dolares,
            total_soles,
            total_dolares           
            from data            
            group by id,
            nro_oc,
            tipo_compra,
            tipo_costo,
            fecha,
            solicitado,
            socio,
            partida,
            servicio,
            subpartida,
            um,
            cant,
            pu_soles,
            pu_dolares,
            subtotal_soles,
            subtotal_dolares,
            total_soles,
            total_dolares
            order by fecha desc
            )""")