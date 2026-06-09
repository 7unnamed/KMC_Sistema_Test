import io

from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError
from odoo.tools.misc import xlsxwriter
from odoo.http import Response

class ProjectProjectView(models.Model):
    _name = 'programacion.pago.cabecera'
    _description = 'Programación de pagos'
    _order = "fecha_programada desc, id desc"
    _rec_name = 'recibo'
    _auto = False

    id = fields.Integer('Payment ID')
    recibo = fields.Char ('Nro. Recibo')
    operacion = fields.Char ('Nro. Operación')
    cargo = fields.Char('Cargo')
    fecha_programada = fields.Date('Fecha Programado')
    ruc = fields.Char('Ruc')
    razon_social = fields.Char('Razon Social')
    centro_de_costo  = fields.Char('Centro de Costo')
    seriefactura = fields.Char('Seriefactura')
    nrofactura = fields.Char('Nrofactura')
    nro_factura = fields.Char('Nro Factura')
    oc = fields.Char('Orden de Compra')
    fecha_factura = fields.Char('Fecha Factura')
    monto_a_pagar = fields.Float('Monto A Pagar')
    detraccion   = fields.Float('Detracción')
    tipo_doc_identidad = fields.Char('Tipo Doc Identidad')
    email = fields.Char('Email')
    forma_pago = fields.Char('Forma Pago')
    codigo_interno = fields.Char('Codigo Interno')
    acc_number = fields.Char('Cuenta Abono / CCI')
    cc_banco_nacion  = fields.Char('Cuenta Abono BN')
    single_play = fields.Char('Single Play')
    factoring = fields.Char('Factoring')
    fecha_vencimiento_factoring = fields.Date('Fecha Vencimiento Factoring')
    pago_al_exterior = fields.Char('Pago Al Exterior')
    tipo_de_registro = fields.Char('Tipo De Registro')
    tipo_cuenta_abono = fields.Char('Tipo Cuenta Abono')
    correlativo = fields.Char('Correlativo')
    tipo_moneda = fields.Char('Tipo Moneda')
    validacion_idc = fields.Char('Validacion Idc')
    tipo = fields.Char('Tipo')
    nro_proform = fields.Char('Nro Proform')
    bs_ss = fields.Char('Bs Ss')
    tipo_operacion = fields.Char('Tipo Operacion')
    año_mes = fields.Char('Año Mes')
    tipo_doc = fields.Char('Tipo Doc')
    estado = fields.Char('Estado')
    filtro = fields.Char('Filtro')
    ids_programacion_pago = fields.One2many('programacion.pago.line', 'ids_programacion_pago')
    tipo_pago = fields.Selection(selection=[
        ('0', 'Regular'),
        ('1', 'Detracción'),
        ('retencion', 'Retención'),
        ('2', 'Planilla de locación'),
        ('3', 'Planilla de 5ta'),
    ], string='Pago')

    constancia_retencion_ids  = fields.One2many(
        'programacion.pago.editable',
        'pago_id',
        string="Constancia Retención"
    )

    def write(self, vals):
        # Lógica adicional antes de escribir
        res = super(ProjectProjectView, self).write(vals)

        # Sincronización del modelo editable con account.payment
        if 'constancia_retencion_ids' in vals:
            for record in self:
                editable_record = self.env['programacion.pago.editable'].search([('pago_id', '=', record.id)], limit=1)
                if editable_record:
                    payment = self.env['account.payment'].browse(record.id)
                    if payment:
                        payment.constancia_retencion = editable_record.constancia_retencion
        return res

    def init(self):
        """ Event Question main report """
        tools.drop_view_if_exists(self._cr, 'programacion_pago_cabecera')
        self._cr.execute(""" CREATE VIEW programacion_pago_cabecera AS (
select p.id, a.name recibo, p.nro_operacion operacion,
COALESCE ((d.name ||'-'|| b.acc_number),'EFECTIVO') cargo,
                                a.date fecha_programada,
                                c.vat ruc,
                                c.name razon_social,
                                an.name centro_de_costo,
                                split_part(a.ref,'-',1) seriefactura,
                                split_part(a.ref,'-',2) nrofactura,
                                a.ref nro_factura,
                                o.name oc,
                                to_char(f.invoice_date,'dd/mm/yyyy')fecha_factura,
                                p.amount monto_a_pagar,
                                p.detraccion,
                                t.l10n_pe_vat_code tipo_doc_identidad,
                                c.email,
                                p.forma_pago,
                                p.codigo_interno,
                                bp.acc_number,
                                bn.acc_number cc_banco_nacion,
                                p.single_play,
                                p.factoring,
                                p.fecha_vencimiento_factoring,
                                p.pago_al_exterior,
                                p.tipo_de_registro,
                                p.tipo_pago,
                                bp.tipo_cuenta as tipo_cuenta_abono,
                                '' correlativo,
                                case when m.name='PEN' then 'S'
                                     when m.name='USD' then 'D' else 'E' end tipo_moneda,
                                p.validacion_idc,
                                '01' tipo,
                                '00' nro_proform,
                                p.bs_ss,
                                '01' tipo_operacion,
                                to_char(f.invoice_date,'yyyymm') año_mes,
                                '6' tipo_doc,
                                p.estado_pago estado,
                                case when p.estado_pago='conciliado' and p.detraccion = 0.00 then 1
                                     when p.estado_pago='conciliado_bn' and p.detraccion > 0.00 then 2
                                     when f.payment_state = 'paid' then 1
                                end filtro
                             from account_payment p
                            inner join account_move a on a.id = p.move_id
                            left join account_move f on f.id = p.nro_liquidacion
                            inner join res_currency m on p.currency_id = m.id
                            left join account_journal d on d.id = a.journal_id
                            left join purchase_order o on p.nro_orden_compra = o.id
                            left join account_analytic_account an on p.account_analytic_id = an.id
                            left join res_partner_bank b on d.bank_account_id = b.id
                            left join res_partner_bank bp on p.partner_bank_id = bp.id
                            left join res_partner_bank bn on p.partner_id = bn.partner_id and bn.bank_id='6'
                            left join res_partner c on p.partner_id= c.id
                            left join l10n_latam_identification_type t on c.l10n_latam_identification_type_id = t.id
                            where a.state in ('posted','second_approve','tree_approve') and p.partner_type='supplier'
                            and p.estado_pago in ('aprobado','conciliado')
                            order by p.id

        )""")

    def conciliar_pago_server_action(self):
        for record in self:
            payment_id = record.env['account.payment'].browse(record.id)
            if payment_id:
                payment_id.sudo().write({'estado_pago': 'conciliado'})
            invoice_id = payment_id.nro_liquidacion
            if invoice_id:
                invoice_id.js_assign_outstanding_line(payment_id.move_id.line_ids.filtered(lambda x: x.debit > 0)[0].id)




class project_line_View(models.Model):
    _name = 'programacion.pago.line'
    _auto = False
    _description = 'Detalle Programación de pagos'
    """One2Many"""
    ids_programacion_pago = fields.Many2one('programacion.pago.cabecera')
    """Details"""
    fecha_programada = fields.Date('Fecha programada')
    orden_compra = fields.Char('Orden de compra')
    factura = fields.Char('Factura')
    proveedor = fields.Char('Proveedor/empleado')
    monto  = fields.Float('Monto')
    detraccion   = fields.Float('Detracción')
    estado = fields.Char('Estado')
    observacion = fields.Char('Observación')

    def init(self):
        tools.drop_view_if_exists(self._cr, 'programacion_pago_line')
        self._cr.execute(""" CREATE VIEW programacion_pago_line AS (
                            select p.id,
                                p.id ids_programacion_pago,
                                a.date fecha_programada,
                                o.name orden_compra,
                                a.ref factura,
                                c.name proveedor,
                                p.amount monto,
                                p.detraccion,
				p.estado_pago estado,
                                p.observacion
                            from account_payment p
                            inner join account_move a on a.id = p.move_id
                            inner join account_journal d on d.id = a.journal_id
                            inner join purchase_order o on p.nro_orden_compra = o.id
                            left join res_partner_bank b on d.bank_account_id = b.id
                            left join res_partner c on p.partner_id= c.id
                            where a.state in ('posted','second_approve','tree_approve') and p.partner_type='supplier'
                            order by p.id

        )""")

class ProgramacionPagoEditable(models.Model):
    _name = 'programacion.pago.editable'
    _description = 'Programacion de Pagos'

    pago_id = fields.Many2one('programacion.pago.cabecera', string="Pago", required=True)
    constancia_retencion = fields.Char('Constancia Retención')
