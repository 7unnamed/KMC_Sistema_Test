# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError


class AccountPayment(models.Model):
    _inherit = "account.payment"

    def default_aprobador_pago(self):
        return self.env['res.users'].search([
            ('aprobador_por_defecto', '=', True)
        ], limit=1)

    # TODO: SOLO LO USA POLIANDINOS
    nombre_persona = fields.Many2one("res.partner", string="Nombre Persona")
    numero_operacion = fields.Char('N° Operación')
    motivo = fields.Char('Motivo')
    condicion = fields.Char('Condición')
    nro_orden_de_pago = fields.Char('N° Orden de Pago')


    account_analytic_id = fields.Many2one("account.analytic.account", string="Centro de Costo")
    monto_porcentaje = fields.Float(string="% Pago")
    nro_liquidacion = fields.Many2one("account.move", string="Liquidación")
    nro_orden_compra = fields.Many2one("purchase.order", string="Lista OC")
    oc_name = fields.Char(string='OC', related="nro_orden_compra.name")
    nro_operacion = fields.Char(string="N° Operación")
    nro_constancia_detraccion = fields.Char(string="N° Constancia Detracción")    
    deuda_oc = fields.Float(string="Monto Deuda OC")
    detraccion = fields.Float(string="Detracción (S/.)")
    retencion = fields.Float(string="Retención (S/.)")
    fecha_factura = fields.Date(string="Fecha Factura")
    aprobador_pago = fields.Many2one(
        'res.users',
        string="Aprobador",
        default=default_aprobador_pago,
    )
    tipo_oc = fields.Char(string="Tipo OC")
    usuario_responsable = fields.Many2one('res.users', string="Usuario Responsable")
    tipo_pago = fields.Selection(selection=[
        ('0', 'Regular'),
        ('1', 'Detracción'),
        ('retencion', 'Retención'),
        ('2', 'Planilla de locación'),
        ('3', 'Planilla de 5ta'),
    ], string='Pago', default='0')
    subtipo_pago = fields.Char(
        string='Subtipo pago'
    )
    estado_pago = fields.Selection(selection=[
        ('borrador', 'Borrador'),
        ('pre-aprobado', 'Pre-aprobado'),
        ('aprobado', 'Aprobado'),
        ('conciliado', 'Conciliado'),
        ('conciliad_bn', 'Conciliado BN'),
        ('cancelado', 'Cancelado')
    ], string='Estado Pago')

    #SCOTIABANK
    observacion = fields.Char(string='Observación')
    nota = fields.Char(string='Comentario')
    forma_pago = fields.Selection(selection=
                    [('1', '1: para Cheque de Gerencia'),
                     ('2','2: para Abono en Cuenta Corriente Scotiabank'),
                     ('3','3: para Abono en Cuenta Ahorros Scotiabank'),
                     ('4','4: para Abono en Cuenta en Otro Banco')],
        string='Forma de Pago', index=True, copy=False, track_visibility='always')
    codigo_interno = fields.Char(string='Codigo Oficina', default='200')
    single_play = fields.Char(string='Single Play', default='')
    email = fields.Char(string='Email',related='partner_id.email')
    factoring = fields.Char(string='Factoring', default='')
    fecha_vencimiento_factoring = fields.Date(string='Fecha Vencimiento Factoring')
    pago_al_exterior= fields.Char(string='Pago al Exterior', default='')

    #BCP
    tipo_de_registro = fields.Char(string='Tipo de Registro', default='A')
    type_list = [('C','Corriente'),('M','Maestra'),('A','Ahorros'),('B','Interbancaria')]
    tipo_cuenta_abono = fields.Selection(string='Tipo Cuenta Abono', selection=type_list,store=True, related='partner_bank_id.tipo_cuenta')
    moneda_cuenta_abono = fields.Many2one("res.currency",string="Moneda Destino", related='partner_bank_id.moneda_bancaria')

    numero_documento = fields.Char(string='Nro_documento', default='0000')
    tipo = fields.Char(string='Tipo', default='')
    validacion_idc= fields.Char(string='Validación IDC', default='S')
    alert_warning_vat= fields.Boolean(string="Alerta", default=False)

    #NACION
    bs_ss = fields.Char(string='BS/SS',  store=True,  related="nro_liquidacion.tipo_detraccion.code")

    @api.onchange('nro_orden_compra')
    def _onchange_nro_orden_compra(self):
        for pago in self:
            if pago.partner_id and pago.nro_orden_compra:
                pago.ref = pago.nro_orden_compra.partner_ref
                pago.deuda_oc = float(pago.nro_orden_compra.amount_total)
                pago.amount = float(pago.nro_orden_compra.amount_total)
                pago.currency_id = pago.nro_orden_compra.currency_id
                pago.fecha_factura = pago.nro_orden_compra.date_approve
                pago.account_analytic_id = pago.nro_orden_compra.account_analytic_id
                pago.tipo_oc = pago.nro_orden_compra.tipo_compra

    @api.onchange('nro_liquidacion', 'tipo_pago')
    def _onchange_nro_liquidacion(self):
        for pago in self:
            if pago.nro_liquidacion:
                detraccion = 0
                retencion = 0
                if pago.nro_liquidacion.tipo_detraccion:
                    detraccion = pago.nro_liquidacion.monto_detraccion
                if pago.nro_liquidacion.l10n_pe_edi_retention_type_id:
                    retencion = pago.nro_liquidacion.l10n_pe_edi_total_retention
                pago.ref = pago.nro_liquidacion.ref
                pago.fecha_factura = pago.nro_liquidacion.date
                pago.account_analytic_id = pago.nro_liquidacion.analytic_account_id
                pago.detraccion = detraccion
                pago.retencion = retencion
                if pago.tipo_pago == '1':
                    pago.currency_id = pago.company_id.currency_id
                    pago.amount = detraccion
                elif pago.tipo_pago == 'retencion':
                    pago.currency_id = pago.company_id.currency_id
                    pago.amount = retencion
                else:
                    pago.currency_id = pago.nro_liquidacion.currency_id
                    if pago.nro_liquidacion.currency_id.name == 'PEN':
                        pago.amount = float(pago.nro_liquidacion.amount_residual) - pago.nro_liquidacion.monto_detraccion - pago.nro_liquidacion.l10n_pe_edi_total_retention
                    else:
                        pago.amount = float(pago.nro_liquidacion.amount_residual) - pago.nro_liquidacion.monto_detraccion_usd - pago.nro_liquidacion.l10n_pe_edi_total_retention

    @api.onchange('amount')
    def _llena_descripcion(self):
        for pago in self:
            if pago.deuda_oc and pago.amount:
                observacion = ''
                porcentaje = 0
                if pago.tipo_pago == '0':
                    porcentaje = round((pago.amount / pago.deuda_oc) * 100)
                    observacion = 'ABONO {0}% De la OC'.format(porcentaje)
                    if pago.nro_orden_compra:
                        observacion += ' {0}'.format(pago.nro_orden_compra.name)
                elif pago.tipo_pago == '1':
                    if pago.nro_liquidacion:
                        tipo_cambio = pago.nro_liquidacion.rate_pe
                    elif pago.nro_orden_compra:
                        tipo_cambio = pago.nro_orden_compra.rate_pe
                    else:
                        tipo_cambio = 1
                    detraccion = pago.detraccion / tipo_cambio
                    porcentaje = round((detraccion / pago.deuda_oc) * 100)
                    observacion = 'Pago de detracción'
                elif pago.tipo_pago == 'retencion':
                    if pago.nro_liquidacion:
                        tipo_cambio = pago.nro_liquidacion.rate_pe
                    elif pago.nro_orden_compra:
                        tipo_cambio = pago.nro_orden_compra.rate_pe
                    else:
                        tipo_cambio = 1
                    retencion = pago.retencion / tipo_cambio
                    porcentaje = round((retencion / pago.deuda_oc) * 100)
                    observacion = 'Pago de retención'
                pago.observacion = observacion
                pago.monto_porcentaje = porcentaje

                if pago.currency_id != pago.moneda_cuenta_abono:
                    pago.alert_warning_vat = True

    @api.onchange('usuario_responsable')
    def _trae_total(self):
        try:
            liquidaciones_compras = self.env['account.move'] 
            for pago in self:
             if pago.usuario_responsable:
                _liquidacion = liquidaciones_compras.search([['usuario_responsable','=', pago.usuario_responsable.id],['move_type', '=', 'in_invoice'],['state','not in',('draft','cancel')],['payment_state','=','not_paid']])
                _deuda_oc = 0 
                _deuda_liquidacion = 0
                for i in _liquidacion:
                            _deuda_oc += i.amount_residual
                            _monto_detraccion = round(float(i.monto_detraccion) * float(i.rate_pe))
                            _monto_retencion = round(float(i.monto_retencion) * float(i.rate_pe))
                            _deuda_liquidacion  += i.amount_residual - _monto_detraccion - _monto_retencion

                pago.deuda_oc = _deuda_oc
                pago.amount = _deuda_liquidacion
                            
        except Exception as e:
                  raise UserError(e)

    # @api.depends('journal_id', 'partner_id', 'partner_type', 'is_internal_transfer', 'tipo_pago', 'currency_id')
    # def _compute_destination_account_id(self):
    #     self.destination_account_id = False
    #     for pay in self:
    #         # if pay.is_internal_transfer:
    #         #     # pay.destination_account_id = pay.journal_id.company_id.transfer_account_id
    #         #     continue
    #         # el
    #         if pay.partner_type == 'customer':
    #             if pay.partner_id:
    #                 pay.destination_account_id = pay.partner_id.with_company(
    #                     pay.company_id).property_account_receivable_id
    #             else:
    #                 pay.destination_account_id = self.env['account.account'].search([
    #                     ('company_id', '=', pay.company_id.id),
    #                     ('internal_type', '=', 'receivable'),
    #                     ('deprecated', '=', False),
    #                 ], limit=1)
    #         elif pay.partner_type == 'supplier':
    #             destination_account_id = pay.partner_id.with_company(pay.company_id).property_account_payable_id
    #
    #             if pay.company_id.cuenta_x_pagar_detraccion and pay.tipo_pago == '1':
    #                 destination_account_id = pay.company_id.cuenta_x_pagar_detraccion
    #             elif pay.company_id.cuenta_x_pagar_retencion and pay.tipo_pago == 'retencion':
    #                 destination_account_id = pay.company_id.cuenta_x_pagar_retencion
    #             elif pay.company_id.cuenta_x_pagar_honorarios_soles and pay.tipo_pago == '2':
    #                 destination_account_id = pay.company_id.cuenta_x_pagar_honorarios_soles
    #             elif pay.company_id.cuenta_x_pagar_5ta_cat and pay.tipo_pago == '3':
    #                 destination_account_id = pay.company_id.cuenta_x_pagar_5ta_cat
    #             elif pay.company_id.cuenta_x_pagar_soles and pay.currency_id.name == 'PEN':
    #                     destination_account_id = pay.company_id.cuenta_x_pagar_soles
    #             elif pay.company_id.cuenta_x_pagar_dolares and pay.currency_id.name == 'USD':
    #                 destination_account_id = pay.company_id.cuenta_x_pagar_dolares
    #
    #             if not destination_account_id:
    #                 destination_account_id = self.env['account.account'].search([
    #                     ('company_id', '=', pay.company_id.id),
    #                     ('internal_type', '=', 'payable'),
    #                     ('deprecated', '=', False),
    #                 ], limit=1)
    #             pay.destination_account_id = destination_account_id

    @api.depends('journal_id', 'partner_id', 'partner_type', 'is_internal_transfer', 'tipo_pago', 'currency_id')
    def _compute_destination_account_id(self):
        for pay in self:
            # Si es transferencia interna, dejamos que Odoo lo maneje normalmente
            if pay.is_internal_transfer:
                pay.destination_account_id = pay.journal_id.company_id.transfer_account_id
                continue

            # En los demás casos, inicializamos como False para luego calcularlo
            pay.destination_account_id = False

            if pay.partner_type == 'customer':
                if pay.partner_id:
                    pay.destination_account_id = pay.partner_id.with_company(
                        pay.company_id).property_account_receivable_id
                else:
                    pay.destination_account_id = self.env['account.account'].search([
                        ('company_id', '=', pay.company_id.id),
                        ('internal_type', '=', 'receivable'),
                        ('deprecated', '=', False),
                    ], limit=1)

            elif pay.partner_type == 'supplier':
                destination_account_id = pay.partner_id.with_company(pay.company_id).property_account_payable_id

                if pay.company_id.cuenta_x_pagar_detraccion and pay.tipo_pago == '1':
                    destination_account_id = pay.company_id.cuenta_x_pagar_detraccion
                elif pay.company_id.cuenta_x_pagar_retencion and pay.tipo_pago == 'retencion':
                    destination_account_id = pay.company_id.cuenta_x_pagar_retencion
                elif pay.company_id.cuenta_x_pagar_honorarios_soles and pay.tipo_pago == '2':
                    destination_account_id = pay.company_id.cuenta_x_pagar_honorarios_soles
                elif pay.company_id.cuenta_x_pagar_5ta_cat and pay.tipo_pago == '3':
                    destination_account_id = pay.company_id.cuenta_x_pagar_5ta_cat
                elif pay.company_id.cuenta_x_pagar_soles and pay.currency_id.name == 'PEN':
                    destination_account_id = pay.company_id.cuenta_x_pagar_soles
                elif pay.company_id.cuenta_x_pagar_dolares and pay.currency_id.name == 'USD':
                    destination_account_id = pay.company_id.cuenta_x_pagar_dolares

                if not destination_account_id:
                    destination_account_id = self.env['account.account'].search([
                        ('company_id', '=', pay.company_id.id),
                        ('internal_type', '=', 'payable'),
                        ('deprecated', '=', False),
                    ], limit=1)

                pay.destination_account_id = destination_account_id