from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class RegistroVentas(models.Model):
    _name = 'registro_venta.14_1'
    _description = "Registro de Ventas"
    _rec_name = 'numero_correlativo'
    _auto = False

    numero_correlativo = fields.Char('N° Correlativo')
    fecha_emision  = fields.Date('F. Emision')
    fecha_vencimiento  = fields.Date('F. Vencimiento')
    tipo_tabla_10 = fields.Char('Tipo Comprobante')
    maquina_registradora = fields.Char('N° Maquina Registradora')
    numero = fields.Char('N° Comprobante')
    tipo_tabla_2 = fields.Char('Tipo Doc.Cliente')
    numero_identificacion = fields.Char('N° Doc')
    razon_social = fields.Char('Razon Social')
    valor_exportacion  = fields.Float('Valor. Export')
    base_imponible_gravada  = fields.Float('Base Imp.Grav')
    importe_exonerado  = fields.Float('Imp. Exonerado')
    importe_inafecta  = fields.Float('Imp. Inafecta')
    isc  = fields.Float('ISC')
    igv  = fields.Float('IGV')
    impuesto_bolsa_plastico  = fields.Float('ICBP')
    otros_tributos  = fields.Float('Otros Tributos')
    importe_total_comprobante  = fields.Float('Importe Tot.')
    tipo_de_cambio  = fields.Float('T.Cambio')
    fecha_modifica  = fields.Date('Fecha Mod')
    tipo_modifica = fields.Char('Tipo Doc.Mod')
    serie_modifica = fields.Char('Serie Mod.')
    numero_modifica = fields.Char('N° Modifica')

    def init(self):
        tools.drop_view_if_exists(self._cr, 'registro_venta_14_1')
        self._cr.execute(""" CREATE VIEW registro_venta_14_1 AS (
            select a.id,
                        'REGMOS'||a.id numero_correlativo,
                        a.date fecha_emision,
                        a.invoice_date_due fecha_vencimiento,
                        t.code tipo_tabla_10,
                        '' maquina_registradora,
                        a.name numero,
                        t2.l10n_pe_vat_code tipo_tabla_2,
                        upper(c.vat)numero_identificacion,
                        upper(a.invoice_partner_display_name)razon_social,
                        0 valor_exportacion,
                        a.amount_untaxed  base_imponible_gravada,
                        0 importe_exonerado,
                        0 importe_inafecta,
                        0 isc,
                        a.amount_tax  igv,
                        0 impuesto_bolsa_plastico,
                        0 otros_tributos,
                        a.amount_total importe_total_comprobante,
                        a.rate_pe tipo_de_cambio,
                        a.l10n_pe_edi_reversal_date fecha_modifica,
                        a.l10n_pe_edi_reversal_type tipo_modifica,
                        a.l10n_pe_edi_reversal_serie serie_modifica,
                        a.l10n_pe_edi_reversal_number numero_modifica
                    from account_move a 
                        inner join account_journal j on j.id=a.journal_id
                        inner join res_partner c on a.partner_id = c.id
                        inner join l10n_latam_identification_type t2 on t2.id = c.l10n_latam_identification_type_id 
                        inner join res_currency m on m.id=a.currency_id
                        left join l10n_latam_document_type t on a.l10n_latam_document_type_id = t.id
                        where a.move_type = 'out_invoice' 
                        and not  a.state = 'draft' 
       
        )""")