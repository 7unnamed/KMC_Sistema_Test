from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class ProjectProjectView(models.Model):
    _name = 'registro.compras.view'
    _description = "Registro de Ventas"
    _rec_name = 'referencia'
    _auto = False

    ruc_empresa = fields.Char('RUC EMPRESA')
    razon_social_proveedor = fields.Char('RAZON SOCIAL PROVEEDOR')
    n_factura = fields.Char('Nº CORRE..')
    n_gr = fields.Char('Nº GUIA REMISION')
    n_nc = fields.Char('F.E. NOTA CREDITO')
    n_orden_compra = fields.Char('Nº COTIZACION')
    forma_de_pago = fields.Char('FORMA DE PAGO')
    credito_dias = fields.Char('DIAS CREDITO')
    fecha_emision = fields.Date('FECHA EMISION')
    fecha_vencimiento = fields.Date('FECHA VMTO.')
    estado = fields.Char('ESTADO')
    moneda = fields.Char('MONEDA')
    rate_pe = fields.Float('TIPO DE CAMBIO')
    tipo_detraccion = fields.Char('TIPO DETRACCIÓN')
    monto_detraccion = fields.Float('IMPORTE DETRACCIÓN')        
    importe_bruto = fields.Float('IMPORTE BRUTO')
    subtotal = fields.Float('SUBTOTAL')
    impuesto = fields.Float('I.G.V.')
    total = fields.Float('TOTAL ')
    monto_nc = fields.Float('IMPORTE NC ')
    total_a_pagar = fields.Float('TOTAL A PAGAR ')
    monto_acuenta = fields.Float('MONTO A CUENTA ')
    monto_pagado = fields.Float('MONTO PAGADO ')
    monto_pendiente = fields.Float('MONTO PDTE. ')
    referencia = fields.Char('Nº ORDEN DE PAGO ')
    observacion = fields.Char('OBS.')


    def init(self):
        tools.drop_view_if_exists(self._cr, 'registro_compras_view')
        self._cr.execute(""" CREATE VIEW registro_compras_view AS (

                  select a.id,
                    upper(c.vat)ruc_empresa,
                    upper(a.invoice_partner_display_name)razon_social_proveedor,
                    upper(a.ref) n_factura,
                    g.name n_gr,
                    nc.name n_nc,
                    a.invoice_origin n_orden_compra,
                    case when (COALESCE(upper(split_part(p.name,' ',1)),'IMMEDIATE')) = 'IMMEDIATE' then 'CONTADO' ELSE 'CREDITO' END forma_de_pago,
                    case when COALESCE(upper(split_part(p.name,' ',1)),'0') ='IMMEDIATE' then 0 else cast(COALESCE(upper(split_part(p.name,' ',1)),'0') as integer)  end credito_dias,
                    a.date fecha_emision,
                    a.invoice_date_due fecha_vencimiento,
                    case when a.state = 'draft' then  'BORRADOR'
                    when a.state = 'posted' then 'PUBLICADO'
                    when a.state = 'cancel' then 'CANCELADO' end estado,
                    CASE WHEN m.name='PEN' then 'SOLES'
                        WHEN m.name='USD' then 'DOLARES' 
                        WHEN m.name ='EUR' then 'EURO' END moneda,
                    a.rate_pe,
                    a.tipo_detraccion,
                    a.monto_detraccion * a.rate_pe monto_detraccion,
                    a.amount_untaxed importe_bruto,
                    a.amount_untaxed subtotal,
                    a.amount_tax impuesto,
                    a.amount_total total,
                    nc.amount_total monto_nc,
                    a.amount_total total_a_pagar,
                    case when (a.amount_residual_signed + a.amount_total) = a.amount_total then 0 else (a.amount_residual_signed + a.amount_total) end monto_acuenta, 
                    (a.amount_residual_signed + a.amount_total) monto_pagado,
                    a.amount_residual monto_pendiente,
                    a.name  referencia,
                    upper(a.narration) observacion
                    from account_move a 
                    inner join account_journal j on j.id=a.journal_id
                    inner join res_partner c on a.partner_id = c.id
                    inner join res_currency m on m.id=a.currency_id
                    left join account_move nc on nc.reversed_entry_id = a.id  and nc.move_type = 'in_refund' 
                    left join l10n_latam_document_type t on a.l10n_latam_document_type_id = t.id
                    left join account_payment_term p on p.id = a.invoice_payment_term_id
                    left join l10n_pe_edi_picking_number g on a.id = g.id
                    where a.move_type = 'in_invoice' 
                    and not  a.state = 'draft'



         
        )""")