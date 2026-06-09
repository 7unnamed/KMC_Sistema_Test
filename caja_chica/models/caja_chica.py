from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class CajaChica(models.Model):
    _name = 'caja.chica'
    _description = 'Caja Chica'
    _rec_name = 'numero_operacion'
    _auto = False

    diario = fields.Char(string = 'Diario')
    nombre_persona = fields.Char(string = 'Nombre Persona')
    ruc = fields.Char(string = 'Ruc')
    proveedor = fields.Char(string = 'Proveedor/Cliente')
    fecha = fields.Date(string = 'Fecha')
    numero_operacion = fields.Char(string = 'N° Operación')
    motivo = fields.Char(string = 'Motivo')
    grupo_costo = fields.Char(string = 'Grupo de Costo')
    importe = fields.Float(string = 'Importe')
    flujo = fields.Char(string = 'Flujo')
    tipo_socio = fields.Char(string = 'Tipo Socio')
    moneda = fields.Char(string = 'Moneda')
    tipo_cambio = fields.Char(string = 'Tasa de Cambio')



    def init(self):
        tools.drop_view_if_exists(self._cr, 'caja_chica')
        self._cr.execute(""" CREATE VIEW caja_chica AS (
                select p.id,j.name diario, cp2.name nombre_persona,
                cp.vat ruc,
                cp.name proveedor,
                a.date fecha,
                p.numero_operacion,
                p.motivo,
                p.account_analytic_id grupo_costo,
                case when p.payment_type = 'inbound' then p.amount else - p.amount end importe,
                case when p.payment_type = 'inbound' then 'INGRESO' else 'EGRESO' end flujo, 
                case when p.partner_type = 'customer' then 'CLIENTE' else 'PROVEEDOR' end tipo_socio,
                m.name moneda,
                a.rate_pe tipo_cambio
                from account_payment p
                inner join account_move a on p.id= a.payment_id and a.payment_id is not null and a.state = 'posted'
                left join account_journal j on j.id = a.journal_id
                inner join res_currency m on m.id = p.currency_id
                left join res_partner cp on cp.id = p.partner_id
                left join res_partner cp2 on cp2.id = p.nombre_persona
                order by fecha desc
        )""")