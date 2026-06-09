from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class ReporteEstadoOC(models.Model):
    _name = 'reporte.estado.so'
    _description = 'Reporte Estado Ventas'
    _order = "fecha_so"
    _rec_name = 'nro_so'
    _auto = False

    fecha_so = fields.Date ('FECHA PED')
    nro_so = fields.Char ('NRO PED')
    rubro = fields.Char ('RUBRO')
    nombre_cliente = fields.Char ('NOMBRE CLIENTE')
    centro_de_costo = fields.Char ('CENTRO DE COSTO')
    moneda = fields.Char ('MONEDA')
    total_sin_igv = fields.Float ('TOTAL SIN IGV')
    total_so = fields.Float ('TOTAL PED')
    total_facturado = fields.Float ('TOTAL FACTURADO')
    porcentaje_pagado = fields.Float ('PAGADO %')
    saldo = fields.Float ('SALDO')
    usuario_solicitante = fields.Char ('USUARIO SOLICITANTE')
    total_pagos = fields.Float ('TOTAL PAGADO')
    detraccion = fields.Float ('DETRACCION')

    def init(self):
        """ Event Question main report """
        tools.drop_view_if_exists(self._cr, 'reporte_estado_so')
        self._cr.execute(""" CREATE VIEW reporte_estado_so AS (
with tmp_reporte_so as (select v.id,
                to_date(to_char(v.date_order, 'dd/mm/yyyy'), 'dd/mm/yyyy') fecha_so,
                v.name nro_so,
                upper(v.rubro) rubro,
                pr.name nombre_cliente,
                cc.name centro_de_costo,
                m.name moneda,
                 avg(v.amount_untaxed) total_sin_igv,
                avg(v.amount_total) total_so,
                coalesce(sum(a.amount_total),0)  total_facturado,
               coalesce(round((sum(p.amount)/ (cast(v.amount_total-avg(p.detraccion) as numeric)))*100,3),0) porcentaje_pagado,
                avg(v.amount_total) - sum(coalesce(p.amount,0)) saldo,
                upper(u.name) usuario_solicitante ,
                sum(coalesce(p.amount,0)) total_pagos,
                avg(coalesce(cast (p.detraccion as numeric),0)) detraccion
                from sale_order v
                left join account_move a on a.invoice_origin = v.name and  a.state in ('posted') and a.move_type ='out_invoice'
                left join (select m.ref,p.*  from account_payment p join account_move m on m.id= p.move_id where m.state not  in ('draft','cancel') and p.partner_type='customer')  p on p.ref = a.name 
                join res_partner pr on v.partner_id = pr.id
                left join account_analytic_account cc on cc.id = v.analytic_account_id
                join res_currency m on v.currency_id = m.id
                join (select u.id,p.name from res_users u join res_partner p on u.partner_id = p.id) u on u.id = v.user_id
                where v.state in ('sale','done')
                group by v.id,
                v.name,
                m.name,
                pr.name,
                cc.name,
                u.name
                order by v.date_order desc)
                select * from tmp_reporte_so
        )""")
