# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _compute_picking_state(self):
        for record in self:
            record.picking_state = record.picking_ids and record.picking_ids[0].state or False
            record.l10n_pe_edi_picking_name = record.picking_ids and record.picking_ids[0].l10n_pe_edi_picking_name or False
            # record.scheduled_date = record.picking_ids and record.picking_ids[0].scheduled_date or False

    zona = fields.Selection(selection=[
        ('Lima', 'Lima'),
        ('Provincia', 'Provincia'),
    ])
    forma_entrega = fields.Char(string='Forma de Entrega')
    contacto_cliente_id = fields.Many2one(
        comodel_name='res.partner',
        string='Contacto Cliente',
    )
    transporte_id = fields.Many2one(
        comodel_name='res.partner',
        string='Empresa transporte',
    )
    picking_state = fields.Selection(selection=[
        ('draft', 'Borrador'),
        ('waiting', 'Esperando otra operación'),
        ('confirmed', 'Esperando'),
        ('assigned', 'Recibido'),
        ('done', 'Preparado'),
        ('facturado', 'Facturado'),
        ('transito', 'Tránsito'),
        ('entregado', 'Entregado'),
        ('parcial', 'Entregado parcial'),
        ('devuelto', 'Devuelto'),
        ('cancel', 'Cancelado'),
    ], string='Estado de albarán', compute='_compute_picking_state')
    scheduled_date = fields.Datetime(
        string='Fecha programada de entrega',
        # compute='_compute_picking_state',
    )
    no_venta = fields.Selection(selection=[
        ('muestra', 'Muestra'),
        ('bonificacion', 'Bonificación'),
        ('donacion', 'Donación'),
        ('merma', 'Merma'),
        ('interno', 'Consumo interno'),
        ('degustaciones', 'Degustaciones'),
    ], string='No venta')
    l10n_pe_edi_picking_name = fields.Char(
        string='Guía electrónica',
        compute='_compute_picking_state'
    )
    nro_oc = fields.Char(string='Nro. OC')
    usuario_responsable = fields.Many2one(
        comodel_name='res.users',
        string='Usuario responsable',
    )

    @api.onchange('no_venta')
    def _onchange_no_venta(self):
        if self.no_venta == 'bonificacion':
            warehouse_id = self.env['stock.warehouse'].search([
                ('name', '=', 'BONFICACIONES'),
            ])
            if not warehouse_id:
                raise UserError('No se encontró el almacén BONFICACIONES')
            self.warehouse_id = warehouse_id
            for line in self.order_line:
                line.discount = 100
        else:
            self.warehouse_id = self.env.user._get_default_warehouse_id()

    def action_confirm(self):
        res = super(SaleOrder, self).action_confirm()
        for record in self:
            for picking_id in record.picking_ids:
                picking_id.nro_oc = record.nro_oc
                if picking_id.l10n_pe_edi_picking_carrier_id and not picking_id.l10n_pe_edi_picking_carrier_doc_type:
                    picking_id._onchange_carrier()
                if picking_id.l10n_pe_edi_picking_starting_point_id and not picking_id.l10n_pe_edi_picking_starting_point_state_id:
                    picking_id._onchange_starting_point()
                    picking_id._onchange_starting_point_district()
                if not picking_id.l10n_pe_edi_picking_arrival_point_id:
                    picking_id.l10n_pe_edi_picking_arrival_point_id = picking_id.sale_id.partner_shipping_id
                    picking_id._onchange_arrival_point()
                    picking_id._onchange_arrival_point_district()
                    picking_id._onchange_arrival_point_province()
        return res

    def _prepare_invoice(self):
        res = super(SaleOrder, self)._prepare_invoice()
        res['l10n_pe_edi_service_order'] = self.nro_oc
        res['usuario_responsable'] = self.usuario_responsable.id
        return res

    @api.onchange('partner_id')
    def _onchange_kmc_partner_id(self):
        if self.partner_id and self.partner_id.user_id:
            self.usuario_responsable = self.partner_id.user_id


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    @api.depends('invoice_lines')
    def _compute_factura_ids(self):
        for record in self:
            record.factura_ids = [(6, 0, record.invoice_lines.mapped('move_id').ids)]

    def get_codigo_proveedor(self):
        for record in self:
            supplier_code = False
            seller_ids = record.product_id.seller_ids
            if seller_ids:
                supplier_code = seller_ids[0].product_code
            record.cod_proveedor = supplier_code

    factura_ids = fields.Many2many(
        comodel_name='account.move',
        compute='_compute_factura_ids',
        string='Facturas',
    )
    date_order = fields.Datetime(
        string='Fecha de pedido',
        related='order_id.date_order',
    )
    picking_state = fields.Selection(
        string='Estado de albarán',
        related='order_id.picking_state',
    )
    cod_proveedor = fields.Char(
        string='Código Proveedor',
        compute='get_codigo_proveedor',
    )

    # Creación de los campos 
    cantidad_facturada = fields.Integer(
        string="Cantidad facturada",
        compute='_compute_invoiced_quantity'
    )

    importe_facturado_sin_igv = fields.Float(
        string="Importe facturado sin igv",
        compute='_compute_invoiced_import_calculate'
    )

    @api.depends('invoice_lines', 'invoice_lines.quantity')
    def _compute_invoiced_quantity(self):
        for record in self:
            if record.factura_ids:
                for line in record.factura_ids:
                    for invoice_line in line.invoice_line_ids:
                        if(invoice_line.product_id == record.product_id):
                            record.cantidad_facturada = invoice_line.quantity if invoice_line.quantity else 0
                            break
                        else:
                            record.cantidad_facturada = 0
            else:
                record.cantidad_facturada = 0
    
    def _compute_invoiced_import_calculate(self):
        for record in self:
            if record.factura_ids:
                for line in record.factura_ids:
                    for invoice_line in line.invoice_line_ids:
                        if(invoice_line.product_id == record.product_id):
                            record.importe_facturado_sin_igv = (invoice_line.quantity if invoice_line.quantity else 0) * (invoice_line.price_unit if invoice_line.price_unit else 0)
                            break
                        else:
                            record.importe_facturado_sin_igv = 0
            else:
                record.importe_facturado_sin_igv = 0

    @api.onchange('product_id')
    def product_id_change(self):
        res = super(SaleOrderLine, self).product_id_change()
        if self.order_id.no_venta == 'bonificacion':
            self.discount = 100
        return res
