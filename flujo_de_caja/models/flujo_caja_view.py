from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class FlujoCajaView(models.Model):
    _name = 'flujo.caja.view'
    _description = 'Flujo de Caja'
    _rec_name = 'operacion'
    _auto = False

    diario = fields.Char('Diario', readonly=True)
    flujo = fields.Char('Flujo', readonly=True)
    tipo_socio = fields.Char('Tipo de Socio', readonly=True)
    moneda = fields.Char('Moneda', readonly=True)
    fecha = fields.Date('Fecha de Operación', readonly=True)
    operacion = fields.Char('N° Operación', readonly=True)
    condicion = fields.Char('Condición')
    nro_orden_de_pago = fields.Char('N° Orden de Pago')
    motivo = fields.Char('Motivo')
    factura = fields.Char('Factura/Concepto', readonly=True)
    razon_social = fields.Char('Socio', readonly=True)
    cci = fields.Char('CCI', readonly=True)
    monto = fields.Float('Monto', readonly=True)


    def init(self):
        tools.drop_view_if_exists(self._cr, 'flujo_caja_view')
        self._cr.execute(""" CREATE VIEW flujo_caja_view AS (
                        select p.id,j.name diario,
                        case when p.payment_type = 'inbound' then 'INGRESO' else 'EGRESO' end flujo, 
                        case when p.partner_type = 'customer' then 'CLIENTE' else 'PROVEEDOR' end tipo_socio,
                        m.name moneda,
                        a.date fecha,
                        p.numero_operacion operacion,
                        p.condicion,
                        p.nro_orden_de_pago, 
                        p.motivo,
                        a.ref factura,
                        cp.name razon_social, 
                        b1.name ||' '||b.acc_number cci, 
                        case when p.payment_type = 'inbound' then p.amount else - p.amount end monto
                        from account_payment p
                        inner join account_move a on p.id= a.payment_id and a.payment_id is not null and a.state = 'posted'
                        inner join account_journal j on j.id = a.journal_id
                        inner join res_currency m on m.id = p.currency_id
                        left join res_partner cp on cp.id = p.partner_id
                        left join  res_partner_bank  b on b.id=p.partner_bank_id
                        left join res_bank b1 on b1.id = b.bank_id
                        order by fecha desc
        )""")