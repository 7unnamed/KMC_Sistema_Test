from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class ProjectProjectView(models.Model):
    _name = 'registro.ventas.view'
    _description = "Registro de Ventas"
    _rec_name = 'n_ft'
    _auto = False

    ruc = fields.Char('Nº RUC')
    razon_social = fields.Char('RAZON SOCIAL')
    n_ft = fields.Char('Nº FT')
    n_gr = fields.Char('Nº G.R.')
    n_nc = fields.Char('Nº NC')
    n_orden_compra = fields.Char('Nº ORDEN DE COMPRA')
    credito_dias = fields.Float('CREDITO DIAS')
    fecha_emision = fields.Date('FECHA EMISION')
    fecha_vencimiento = fields.Date('FECHA VMTO.')
    moneda = fields.Char('MONEDA')
    rate_pe = fields.Float('TIPO DE CAMBIO')
    tipo_detraccion = fields.Char('TIPO DETRACCIÓN')
    monto_detraccion = fields.Float('IMPORTE DETRACCIÓN')        
    subtotal = fields.Float('SUBTOTAL')
    impuesto = fields.Float('I.G.V.')
    total = fields.Float('TOTAL ')
    subtotal_nc = fields.Float('MONTO NC ')
    total_nc = fields.Float('TOTAL - NC ')
    monto_por_cobrar = fields.Float('MONTO POR COBRAR ')
    monto_acuenta = fields.Float('MONTO A CUENTA ')
    monto_pagado = fields.Float('MONTO PAGADO ')
    monto_pendiente = fields.Float('MONTO PENDIENTE ')
    referencia = fields.Char('REFERENCIA')
    estado = fields.Char('ESTADO')
    comentario = fields.Char('COMENTARIO')


    def init(self):
        tools.drop_view_if_exists(self._cr, 'registro_ventas_view')
        self._cr.execute(""" CREATE VIEW registro_ventas_view AS (

                select a.id,
                    upper(c.vat)ruc,
                    upper(a.invoice_partner_display_name)razon_social,
                    a.name n_ft,
                    g.name n_gr,
                    nc.name n_nc,
                    a.invoice_origin n_orden_compra,
                    case when COALESCE(upper(split_part(p.name,' ',1)),'0') ='IMMEDIATE' then 0 else cast(COALESCE(upper(split_part(p.name,' ',1)),'0') as integer)  end credito_dias,
                    a.date fecha_emision,
                    a.invoice_date_due fecha_vencimiento,
                    CASE WHEN m.name='PEN' then 'SOLES'
                        WHEN m.name='USD' then 'DOLARES' 
                        WHEN m.name ='EUR' then 'EURO' END moneda,
                    a.rate_pe,
                    a.tipo_detraccion,
                    a.monto_detraccion * a.rate_pe monto_detraccion,
                    a.amount_untaxed  subtotal,
                    a.amount_tax  impuesto,
                    a.amount_total  total,
                    nc.amount_untaxed subtotal_nc,
                    nc.amount_total  total_nc,
                    a.amount_total monto_por_cobrar,
                    pa.amount  monto_acuenta,
                    pa.amount  monto_pagado,
                    (a.amount_total - pa.amount)  monto_pendiente,
                    upper(a.ref)  referencia,
                    case when a.state = 'draft' then  'BORRADOR'
                    when a.state = 'posted' and nc.name is null then 'ACTIVO'
                    when a.state = 'cancel' or not nc.name is null then 'CANCELADO' end estado,
                    upper(a.narration)comentario
                    from account_move a 
                    inner join account_journal j on j.id=a.journal_id
                    left join (select a.ref, sum(p.amount) amount from account_move a join account_payment p on a.payment_id = p.id where a.state !='draft'
group by a.ref) as pa on pa.ref = a.name
                    inner join res_partner c on a.partner_id = c.id
                    inner join res_currency m on m.id=a.currency_id
                    left join account_move nc on nc.reversed_entry_id = a.id  and nc.move_type = 'out_refund' 
                    left join l10n_latam_document_type t on a.l10n_latam_document_type_id = t.id
                    left join account_payment_term p on p.id = a.invoice_payment_term_id
                    left join l10n_pe_edi_picking_number g on a.id = g.id
                    where a.move_type = 'out_invoice' 
                    and not  a.state = 'draft'
       
        )""")