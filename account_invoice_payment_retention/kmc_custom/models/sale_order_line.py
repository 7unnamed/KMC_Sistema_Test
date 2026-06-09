# -*- coding: utf-8 -*-

from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    @api.depends('order_id.picking_ids')
    def _compute_fch_ingreso_almacen(self):
        for record in self:
            record.fch_ingreso_almacen = False
            picking_ids = record.order_id.picking_ids.filtered(lambda x: x.state == 'done')
            if picking_ids:
                record.fch_ingreso_almacen = picking_ids[0].date_done

    @api.depends('qty_delivered', 'product_uom_qty')
    def _compute_efectividad(self):
        for record in self:
            if record.product_uom_qty > 0:
                record.efectividad = (record.qty_delivered / record.product_uom_qty) * 100
            else:
                record.efectividad = 0

    @api.depends('qty_delivered', 'product_uom_qty')
    def _compute_diferencia(self):
        for record in self:
            diferencia = record.product_uom_qty - record.qty_delivered
            observacion = 'Despacho total'
            if diferencia:
                if diferencia == record.product_uom_qty:
                    observacion = 'No se despachó'
                else:
                    observacion = 'Despacho parcial'
            record.diferencia = diferencia
            record.observacion = observacion

    @api.depends('product_id')
    def _compute_proveedor_id(self):
        for record in self:
            proveedor_ids = record.product_id.seller_ids.name
            record.proveedor_id = proveedor_ids[0] if proveedor_ids else False

    @api.depends('invoice_lines', 'invoice_lines.quantity')
    def _compute_invoiced_quantity_7(self):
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



    sale_create_date = fields.Datetime(
        string='Fecha de creación',
        related='order_id.create_date',
        store=True,
    )
    efectividad = fields.Float(
        string='Efectividad (%)',
        compute='_compute_efectividad',
    )
    fch_ingreso_almacen = fields.Datetime(
        string='Fecha ingreso',
        compute='_compute_fch_ingreso_almacen',
    )
    diferencia = fields.Float(
        string='Diferencia',
        compute='_compute_diferencia',
    )
    observacion = fields.Char(
        string='Observación',
        compute='_compute_diferencia',
    )
    case = fields.Integer(
        string='Case Pack',
        related='product_id.case',
    )
    precio_distinto = fields.Boolean(
        string='Precio distinto',
    )

    marca_id = fields.Many2one(
        related='product_id.marca_id',
        string='Marca'
    )
    proveedor_id = fields.Many2one(
        comodel_name='res.partner',
        compute='_compute_proveedor_id',
        string='Proveedor',
        store=True,
    )
    familia_id = fields.Many2one(
        related='product_id.familia_id',
        string='Familia'
    )
    sub_familia_id = fields.Many2one(
        related='product_id.sub_familia_id',
        string='Sub Familia'
    )
    cod_kmc = fields.Char(
        related='product_id.cod_kmc',
        string='Código KMC'
    )
    ean13 = fields.Char(
        related='product_id.ean13',
        string='EAN 13'
    )
    category_id = fields.Many2many(
        related='order_partner_id.category_id',
        string='Categorías de cliente'
    )
    usuario_responsable = fields.Many2one(
        string='Usuario responsable',
        related='order_id.usuario_responsable',
        store=True,
    )

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        res = super().fields_get(allfields, attributes)
        if res.get('write_uid'):
            res['write_uid']['searchable'] = False
            res['write_uid']['sortable'] = False
        if res.get('product_uom_category_id'):
            res['product_uom_category_id']['searchable'] = False
            res['product_uom_category_id']['sortable'] = False
        if res.get('company_id'):
            res['company_id']['searchable'] = False
            res['company_id']['sortable'] = False
        if res.get('create_date'):
            res['create_date']['searchable'] = False
            res['create_date']['sortable'] = False
        if res.get('create_uid'):
            res['create_uid']['searchable'] = False
            res['create_uid']['sortable'] = False
        if res.get('qty_delivered_manual'):
            res['qty_delivered_manual']['searchable'] = False
            res['qty_delivered_manual']['sortable'] = False
        if res.get('is_expense'):
            res['is_expense']['searchable'] = False
            res['is_expense']['sortable'] = False
        if res.get('is_downpayment'):
            res['is_downpayment']['searchable'] = False
            res['is_downpayment']['sortable'] = False
        if res.get('is_service'):
            res['is_service']['searchable'] = False
            res['is_service']['sortable'] = False
        if res.get('analytic_tag_ids'):
            res['analytic_tag_ids']['searchable'] = False
            res['analytic_tag_ids']['sortable'] = False
        if res.get('id'):
            res['id']['searchable'] = False
            res['id']['sortable'] = False
        if res.get('tax_id'):
            res['tax_id']['searchable'] = False
            res['tax_id']['sortable'] = False
        if res.get('purchase_line_ids'):
            res['purchase_line_ids']['searchable'] = False
            res['purchase_line_ids']['sortable'] = False
        if res.get('analytic_line_ids'):
            res['analytic_line_ids']['searchable'] = False
            res['analytic_line_ids']['sortable'] = False
        if res.get('invoice_lines'):
            res['invoice_lines']['searchable'] = False
            res['invoice_lines']['sortable'] = False
        if res.get('sale_order_option_ids'):
            res['sale_order_option_ids']['searchable'] = False
            res['sale_order_option_ids']['sortable'] = False
        if res.get('qty_delivered_method'):
            res['qty_delivered_method']['searchable'] = False
            res['qty_delivered_method']['sortable'] = False
        if res.get('product_packaging'):
            res['product_packaging']['searchable'] = False
            res['product_packaging']['sortable'] = False
        if res.get('product_template_id'):
            res['product_template_id']['searchable'] = False
            res['product_template_id']['sortable'] = False
        if res.get('price_reduce_taxinc'):
            res['price_reduce_taxinc']['searchable'] = False
            res['price_reduce_taxinc']['sortable'] = False
        if res.get('project_id'):
            res['project_id']['searchable'] = False
            res['project_id']['sortable'] = False
        if res.get('price_reduce'):
            res['price_reduce']['searchable'] = False
            res['price_reduce']['sortable'] = False
        if res.get('order_id'):
            res['order_id']['searchable'] = False
            res['order_id']['sortable'] = False
        if res.get('route_id'):
            res['route_id']['searchable'] = False
            res['route_id']['sortable'] = False
        if res.get('sequence'):
            res['sequence']['searchable'] = False
            res['sequence']['sortable'] = False
        if res.get('price_subtotal'):
            res['price_subtotal']['searchable'] = False
            res['price_subtotal']['sortable'] = False
        if res.get('task_id'):
            res['task_id']['searchable'] = False
            res['task_id']['sortable'] = False
        if res.get('display_type'):
            res['display_type']['searchable'] = False
            res['display_type']['sortable'] = False
        if res.get('price_tax'):
            res['price_tax']['searchable'] = False
            res['price_tax']['sortable'] = False
        if res.get('write_date'):
            res['write_date']['searchable'] = False
            res['write_date']['sortable'] = False
        if res.get('product_uom'):
            res['product_uom']['searchable'] = False
            res['product_uom']['sortable'] = False
        if res.get('product_no_variant_attribute_value_ids'):
            res['product_no_variant_attribute_value_ids']['searchable'] = False
            res['product_no_variant_attribute_value_ids']['sortable'] = False
        if res.get('product_custom_attribute_value_ids'):
            res['product_custom_attribute_value_ids']['searchable'] = False
            res['product_custom_attribute_value_ids']['sortable'] = False
        if res.get('salesman_id'):
            res['salesman_id']['searchable'] = False
            res['salesman_id']['sortable'] = False
        return res
