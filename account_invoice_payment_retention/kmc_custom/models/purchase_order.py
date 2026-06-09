# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from dateutil.relativedelta import relativedelta

from odoo import api, models, fields
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def action_create_invoice(self):
        res = super(PurchaseOrder, self).action_create_invoice()
        if 'res_id' in res:
            for move_id in self.env['account.move'].browse(res['res_id']):
                move_id._onchange_partner_id()
                if move_id.invoice_payment_term_id:
                    move_id._onchange_recompute_dynamic_lines()
        return res

    def _compute_recepcion(self):
        fch_actual = fields.Datetime.now()
        for record in self:
            recepcion = 'pendiente'
            estado = 'abierto'
            for line in record.order_line:
                if 0 < line.qty_received < line.product_qty:
                    recepcion = 'parcial'
                    break
                if line.qty_received == line.product_qty and recepcion == 'pendiente':
                    recepcion = 'completo'
            if recepcion in ['pendiente', 'parcial'] and record.date_planned and fch_actual >= record.date_planned:
                estado = 'vencido'
            if recepcion == 'completo':
                estado = 'cerrado'
            record.recepcion = recepcion
            record.estado = estado

    recepcion = fields.Selection(selection=[
        ('pendiente', 'Pendiente'),
        ('parcial', 'Parcial'),
        ('completo', 'Completo'),
    ], string='Recepción', compute='_compute_recepcion')
    estado = fields.Selection(selection=[
        ('abierto', 'Abierto'),
        ('cerrado', 'Cerrado'),
        ('vencido', 'Vencido'),
    ], string='Estado', compute='_compute_recepcion')
    tipo_compra_kmc = fields.Selection(selection=[
        ('local', 'Local'),
        ('importacion', 'Importación'),
    ], string='Tipo de compra', default='local')
    tipo_carga_kmc = fields.Selection(selection=[
        ('Mixto', 'Mixto'),
        ('Full', 'Full'),
    ], string='Tipo de carga')
    agente_id = fields.Many2one(
        string='Agente logístico',
        comodel_name='res.partner',
    )
    tipo_contenedor_kmc = fields.Selection(selection=[
        ('20 ft', '20 ft'),
        ('40 ft', '40 ft'),
        ('40 ft HC', '40 ft HC'),
    ], string='Tipo de contenedor')
    tipo_pallet = fields.Char(string='Tipo de pallet')
    importacion_kmc = fields.Binary(string='Importación')
    importacion_id = fields.Many2one(
        comodel_name='orden.importacion',
        string='Importación'
    )

    @api.depends('picking_ids.date_done')
    def _compute_effective_date(self):
        for order in self:
            pickings = order.picking_ids.filtered(lambda x: x.state == 'done' and x.location_dest_id.usage == 'internal' and x.date_done)
            order.effective_date = max(pickings.mapped('date_done'), default=False)

    @api.onchange('partner_id', 'company_id')
    def onchange_partner_id(self):
        res = super(PurchaseOrder, self).onchange_partner_id()
        if self.partner_id:
            for line in self.order_line:
                line.cod_proveedor = line.get_codigo_proveedor()
        return res

    def conagra_report(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Importacion')

        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
        })

        ws.write(1, 0, 'Tipo de carga')
        ws.write(1, 1, self.tipo_carga_kmc if self.tipo_carga_kmc else '')
        ws.write(2, 0, 'Shipper/Freight Forwarder Nombre')
        ws.write(2, 1, self.agente_id.name if self.agente_id else '')
        ws.write(3, 0, 'Shipper/Freight Forwarder Dirección')
        ws.write(3, 1, self.agente_id.street if self.agente_id else '')
        ws.write(4, 0, 'Shipper/Freight Forwarder Persona de Contacto')
        ws.write(4, 1, self.agente_id.child_ids[0].name if self.agente_id.child_ids else '')
        ws.write(5, 0, 'Shipper/Freight Forwarder Correo Persona Contacto')
        ws.write(5, 1, self.agente_id.child_ids[0].email if self.agente_id.child_ids else '')
        ws.write(6, 0, 'Fecha de emisión')
        ws.write(6, 1, self.date_order - relativedelta(hours=5) if self.date_order else '', fch_style)
        ws.write(7, 0, 'Fecha Estimada de Llegada')
        ws.write(7, 1, self.date_planned - relativedelta(hours=5) if self.date_planned else '', fch_style)
        ws.write(8, 0, 'Condiciones de Pago')
        ws.write(8, 1, self.payment_term_id.name if self.payment_term_id else '')
        ws.write(9, 0, 'Incoterm')
        ws.write(9, 1, self.incoterm_id.code if self.incoterm_id else '')
        ws.write(10, 0, 'Tipo de Container')
        ws.write(10, 1, self.tipo_contenedor_kmc if self.tipo_contenedor_kmc else '')
        ws.write(11, 0, 'Tipo de Pallet')
        ws.write(11, 1, self.tipo_pallet if self.tipo_pallet else '')

        ws.write(14, 1, 'PO #')
        ws.write(14, 2, 'Proveedor')
        ws.write(14, 3, 'Código Producto')
        ws.write(14, 4, 'Pack Size')
        ws.write(14, 5, 'Descripción Producto')
        ws.write(14, 6, 'Cantidad (Cajas)')
        ws.write(14, 7, 'Cajas/Layer')
        ws.write(14, 8, 'Cajas/Pallet')
        ws.write(14, 9, 'Cubicaje/Caja')
        ws.write(14, 10, 'Peso/Caja')
        ws.write(14, 11, 'Precio Unit')
        ws.write(14, 12, 'Total Layers')
        ws.write(14, 13, 'Total Pallets')
        ws.write(14, 14, 'Total Cubicaje')
        ws.write(14, 15, 'Total Peso')
        ws.write(14, 16, 'Total Monto')
        total_caja_pallet = 0
        total_cubicaje = 0
        total_peso = 0
        total_monto = 0

        for num, line in enumerate(self.order_line):
            caja_pallet = line.product_id.caja_pallet
            sub_total_cubicaje = line.product_qty * line.product_id.volume
            sub_total_peso = line.product_qty * line.product_id.caja_peso
            sub_total_monto = line.product_qty * line.price_unit
            total_caja_pallet += caja_pallet
            total_cubicaje += sub_total_cubicaje
            total_peso += sub_total_peso
            total_monto += sub_total_monto
            ws.write(15 + num, 1, self.name)
            ws.write(15 + num, 2, self.partner_id.name)
            ws.write(15 + num, 3, line.cod_proveedor)
            ws.write(15 + num, 4, line.product_id.case)
            ws.write(15 + num, 5, line.product_id.description_purchase if line.product_id.description_purchase else line.name)
            ws.write(15 + num, 6, line.product_qty / line.product_id.case if line.product_id.case else 0)
            ws.write(15 + num, 7, line.product_id.caja_layer)
            ws.write(15 + num, 8, caja_pallet)
            ws.write(15 + num, 9, line.product_id.volume)
            ws.write(15 + num, 10, line.product_id.caja_peso)
            ws.write(15 + num, 11, line.price_unit)
            ws.write(15 + num, 12, (line.product_qty / line.product_id.case) / line.product_id.caja_layer if line.product_id.case and line.product_id.caja_layer else 0)
            ws.write(15 + num, 13, line.product_qty / line.product_id.caja_pallet if line.product_id.caja_pallet else 0)
            ws.write(15 + num, 14, sub_total_cubicaje)
            ws.write(15 + num, 15, sub_total_peso)
            ws.write(15 + num, 16, sub_total_monto)

        ws.write(1, 6, 'Total Pallets')
        ws.write(2, 6, total_caja_pallet)
        ws.write(1, 7, 'Total Cubicaje')
        ws.write(2, 7, total_cubicaje)
        ws.write(1, 8, 'Total Peso')
        ws.write(2, 8, total_peso)
        ws.write(1, 9, 'Total Monto')
        ws.write(2, 9, total_monto)

        ws.set_column('A:Q', 16)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.importacion_kmc = base64.b64encode(data)
            filename_field = ('Importacion_{0}'.format(self.name))

            if self.importacion_kmc:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=purchase.order'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=importacion_kmc'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def voortman_report(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Importacion')

        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
        })

        ws.write(1, 0, 'Tipo de carga')
        ws.write(1, 1, self.tipo_carga_kmc if self.tipo_carga_kmc else '')
        ws.write(2, 0, 'Shipper/Freight Forwarder Nombre')
        ws.write(2, 1, self.agente_id.name if self.agente_id else '')
        ws.write(3, 0, 'Shipper/Freight Forwarder Dirección')
        ws.write(3, 1, self.agente_id.street if self.agente_id else '')
        ws.write(4, 0, 'Shipper/Freight Forwarder Persona de Contacto')
        ws.write(4, 1, self.agente_id.child_ids[0].name if self.agente_id.child_ids else '')
        ws.write(5, 0, 'Shipper/Freight Forwarder Correo Persona Contacto')
        ws.write(5, 1, self.agente_id.child_ids[0].email if self.agente_id.child_ids else '')
        ws.write(6, 0, 'Fecha de emisión')
        ws.write(6, 1, self.date_order - relativedelta(hours=5) if self.date_order else '', fch_style)
        ws.write(7, 0, 'Fecha Estimada de Llegada')
        ws.write(7, 1, self.date_planned - relativedelta(hours=5) if self.date_planned else '', fch_style)
        ws.write(8, 0, 'Condiciones de Pago')
        ws.write(8, 1, self.payment_term_id.name if self.payment_term_id else '')
        ws.write(9, 0, 'Incoterm')
        ws.write(9, 1, self.incoterm_id.code if self.incoterm_id else '')
        ws.write(10, 0, 'Tipo de Container')
        ws.write(10, 1, self.tipo_contenedor_kmc if self.tipo_contenedor_kmc else '')

        ws.write(14, 1, 'PO #')
        ws.write(14, 2, 'Proveedor')
        ws.write(14, 3, 'Descripción Producto')
        ws.write(14, 4, 'SAP N°')
        ws.write(14, 5, 'Código Caja')
        ws.write(14, 6, 'Código Empaque')
        ws.write(14, 7, 'Formato Empaque')
        ws.write(14, 8, 'Cantidad Layers')
        ws.write(14, 9, 'Cajas/Layer')
        ws.write(14, 10, 'Layers/Pallet')
        ws.write(14, 11, 'Cajas/Pallet')
        ws.write(14, 12, 'Cubicaje/Caja')
        ws.write(14, 13, 'Peso/Caja')
        ws.write(14, 14, 'Precio Unit')
        ws.write(14, 15, 'Total Cajas')
        ws.write(14, 16, 'Total Pallets')
        ws.write(14, 17, 'Total Cubicaje')
        ws.write(14, 18, 'Total Peso')
        ws.write(14, 19, 'Total Monto')
        total_cajas = 0
        total_pallets = 0
        total_cubicaje = 0
        total_peso = 0
        total_monto = 0

        for num, line in enumerate(self.order_line):
            sub_total_caja = line.product_id.ctd_layers * line.product_id.caja_layer
            sub_total_pallets = line.product_id.ctd_layers / line.product_id.layer_pallet if line.product_id.layer_pallet else 0
            sub_total_cubicaje = line.product_id.ctd_layers * line.product_id.caja_pallet
            sub_total_peso = line.product_id.ctd_layers * line.product_id.volume
            sub_total_monto = line.product_id.ctd_layers * line.product_id.caja_peso
            total_cajas += sub_total_caja
            total_pallets += sub_total_pallets
            total_cubicaje += sub_total_cubicaje
            total_peso += sub_total_peso
            total_monto += sub_total_monto
            ws.write(15 + num, 1, self.name)
            ws.write(15 + num, 2, self.partner_id.name)
            ws.write(15 + num, 3, line.name)
            ws.write(15 + num, 4, '??')  # SAP N°
            ws.write(15 + num, 5, line.cod_proveedor)
            ws.write(15 + num, 6, '??')  # Código Empaque
            ws.write(15 + num, 7, '??')  # Formato Empaque
            ws.write(15 + num, 8, line.product_id.ctd_layers)  # Cantidad Layers
            ws.write(15 + num, 9, line.product_id.caja_layer)  # Cajas/Layer
            ws.write(15 + num, 10, line.product_id.layer_pallet)  # Cajas/Pallet
            ws.write(15 + num, 11, line.product_id.caja_pallet)  # Cubicaje/Caja
            ws.write(15 + num, 12, line.product_id.volume)  # Peso/Caja
            ws.write(15 + num, 13, line.product_id.caja_peso)
            ws.write(15 + num, 14, line.price_unit)
            ws.write(15 + num, 15, sub_total_caja)
            ws.write(15 + num, 16, sub_total_pallets)
            ws.write(15 + num, 17, sub_total_cubicaje)
            ws.write(15 + num, 18, sub_total_peso)
            ws.write(15 + num, 19, sub_total_monto)

        ws.write(1, 6, 'Total Cajas')
        ws.write(2, 6, total_cajas)
        ws.write(1, 7, 'Total Pallets')
        ws.write(2, 7, total_pallets)
        ws.write(1, 8, 'Total Cubicaje')
        ws.write(2, 8, total_cubicaje)
        ws.write(1, 9, 'Total Peso')
        ws.write(2, 9, total_peso)
        ws.write(1, 10, 'Total Monto')
        ws.write(2, 10, total_monto)

        ws.set_column('A:T', 16)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.importacion_kmc = base64.b64encode(data)
            filename_field = ('Importacion_{0}'.format(self.name))

            if self.importacion_kmc:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=purchase.order'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=importacion_kmc'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    def unilever_report(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Importacion')

        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
        })

        ws.write(1, 0, 'Tipo de carga')
        ws.write(1, 1, self.tipo_carga_kmc if self.tipo_carga_kmc else '')
        ws.write(2, 0, 'Shipper/Freight Forwarder Nombre')
        ws.write(2, 1, self.agente_id.name if self.agente_id else '')
        ws.write(3, 0, 'Shipper/Freight Forwarder Dirección')
        ws.write(3, 1, self.agente_id.street if self.agente_id else '')
        ws.write(4, 0, 'Shipper/Freight Forwarder Persona de Contacto')
        ws.write(4, 1, self.agente_id.child_ids[0].name if self.agente_id.child_ids else '')
        ws.write(5, 0, 'Shipper/Freight Forwarder Correo Persona Contacto')
        ws.write(5, 1, self.agente_id.child_ids[0].email if self.agente_id.child_ids else '')
        ws.write(6, 0, 'Fecha de emisión')
        ws.write(6, 1, self.date_order - relativedelta(hours=5) if self.date_order else '', fch_style)
        ws.write(7, 0, 'Fecha Estimada de Llegada')
        ws.write(7, 1, self.date_planned - relativedelta(hours=5) if self.date_planned else '', fch_style)
        ws.write(8, 0, 'Condiciones de Pago')
        ws.write(8, 1, self.payment_term_id.name if self.payment_term_id else '')
        ws.write(9, 0, 'Incoterm')
        ws.write(9, 1, self.incoterm_id.code if self.incoterm_id else '')
        ws.write(10, 0, 'Tipo de Container')
        ws.write(10, 1, self.tipo_contenedor_kmc if self.tipo_contenedor_kmc else '')
        ws.write(11, 0, 'Tipo de Pallet')
        ws.write(11, 1, self.tipo_pallet if self.tipo_pallet else '')

        ws.write(14, 1, 'PO #')
        ws.write(14, 2, 'Proveedor')
        ws.write(14, 3, 'Cód. Caja Orden')
        ws.write(14, 4, 'UPC Caja / Cod GTIN')
        ws.write(14, 5, 'Código Producto')
        ws.write(14, 6, 'Número DU')
        ws.write(14, 7, 'Empaque')
        ws.write(14, 8, 'Descripción Producto')
        ws.write(14, 9, 'Cantidad (Cajas)')
        ws.write(14, 10, 'Cajas/Layer')
        ws.write(14, 11, 'Layers/Pallet')
        ws.write(14, 12, 'Cajas/Pallet')
        ws.write(14, 13, 'Cubicaje/Caja')
        ws.write(14, 14, 'Peso/Caja')
        ws.write(14, 15, 'Precio Unit')
        ws.write(14, 16, 'Total Layers')
        ws.write(14, 17, 'Total Pallets')
        ws.write(14, 18, 'Total Cubicaje')
        ws.write(14, 19, 'Total Peso')
        ws.write(14, 20, 'Total Monto')
        total_caja_pallet = 0
        total_cubicaje = 0
        total_peso = 0
        total_monto = 0

        for num, line in enumerate(self.order_line):
            sub_total_layers = line.product_qty / line.product_id.caja_layer if line.product_id.caja_layer else 0
            sub_total_pallets = line.product_qty / line.product_id.caja_pallet if line.product_id.caja_pallet else 0
            sub_total_cubicaje = line.product_qty * line.product_id.volume
            sub_total_peso = line.product_qty * line.product_id.caja_peso
            sub_total_monto = line.product_qty * line.price_unit
            total_caja_pallet += sub_total_pallets
            total_cubicaje += sub_total_cubicaje
            total_peso += sub_total_peso
            total_monto += sub_total_monto
            ws.write(15 + num, 1, self.name)  # PO # (KMC)
            ws.write(15 + num, 2, self.partner_id.name)  # Proveedor
            ws.write(15 + num, 3, line.product_id.cod_caja_orden if line.product_id.cod_caja_orden else '')  # Cód. Caja Orden
            ws.write(15 + num, 4, line.product_id.upc_gtin if line.product_id.upc_gtin else '')  # UPC Caja / Cod GTIN
            ws.write(15 + num, 5, line.cod_proveedor)  # Código Producto
            ws.write(15 + num, 6, line.product_id.numero_du if line.product_id.numero_du else '')  # Número DU
            ws.write(15 + num, 7, "??")  # Empaque
            ws.write(15 + num, 8, line.name)  # Descripción Producto
            ws.write(15 + num, 9, line.product_qty)  # Cantidad (Cajas)
            ws.write(15 + num, 10, line.product_id.caja_layer)  # Cajas/Layer
            ws.write(15 + num, 11, line.product_id.layer_pallet)  # Layers/Pallet
            ws.write(15 + num, 12, line.product_id.caja_pallet)  # Cajas/Pallet
            ws.write(15 + num, 13, line.product_id.volume)  # Cubicaje/Caja
            ws.write(15 + num, 14, line.product_id.caja_peso)  # Peso/Caja
            ws.write(15 + num, 15, line.price_unit)  # Precio Unit
            ws.write(15 + num, 16, sub_total_layers)  # Total Layers
            ws.write(15 + num, 17, sub_total_pallets)  # Total Pallets
            ws.write(15 + num, 18, sub_total_cubicaje)  # Total Cubicaje
            ws.write(15 + num, 19, sub_total_peso)  # Total Peso
            ws.write(15 + num, 20, sub_total_monto)  # Total Monto

        ws.write(1, 6, 'Total Pallets')
        ws.write(2, 6, total_caja_pallet)
        ws.write(1, 7, 'Total Cubicaje')
        ws.write(2, 7, total_cubicaje)
        ws.write(1, 8, 'Total Peso')
        ws.write(2, 8, total_peso)
        ws.write(1, 9, 'Total Monto')
        ws.write(2, 9, total_monto)

        ws.set_column('A:Q', 16)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.importacion_kmc = base64.b64encode(data)
            filename_field = ('Importacion_{0}'.format(self.name))

            if self.importacion_kmc:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=purchase.order'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=importacion_kmc'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    @api.depends('order_id.picking_ids')
    def _compute_fch_ingreso_almacen(self):
        for record in self:
            record.fch_ingreso_almacen = False
            picking_ids = record.order_id.picking_ids.filtered(lambda x: x.state == 'done')
            if picking_ids:
                record.fch_ingreso_almacen = picking_ids[0].date_done

    @api.depends('qty_received', 'product_qty')
    def _compute_efectividad(self):
        for record in self:
            if record.product_qty > 0:
                record.efectividad = (record.qty_received / record.product_qty) * 100
            else:
                record.efectividad = 0

    @api.depends('qty_received', 'product_qty')
    def _compute_diferencia(self):
        for record in self:
            diferencia = record.product_qty - record.qty_received
            observacion = 'Ingreso total'
            if diferencia:
                if diferencia == record.product_qty:
                    observacion = 'No ingresó'
                else:
                    observacion = 'Ingreso parcial'
            record.diferencia = diferencia
            record.observacion = observacion

    purchase_create_date = fields.Datetime(
        string='Fecha de creación',
        related='order_id.create_date',
        store=True,
    )
    efectividad = fields.Float(
        string='Cumplimiento (%)',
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
    ean13 = fields.Char(
        string='EAN 13',
    )
    cod_proveedor = fields.Char(
        string='Código Proveedor',
    )

    def get_codigo_proveedor(self):
        supplier_code = False
        seller_ids = self.product_id.seller_ids.filtered(lambda x: x.name == self.partner_id)
        if seller_ids:
            supplier_code = seller_ids[0].product_code
        return supplier_code

    def get_ctd_cajas(self):
        ctd_cajas = 0
        if self.product_id.case:
            ctd_cajas = round(self.product_qty / self.product_id.case, 2)
        return ctd_cajas

    def get_costo_caja(self):
        costo_caja = 0
        if self.product_id.case:
            ctd_cajas = round(self.product_qty / self.product_id.case, 2)
            costo_caja = self.product_qty * self.price_unit / ctd_cajas
        return costo_caja

    @api.onchange('product_id', 'company_id')
    def onchange_product_id(self):
        super(PurchaseOrderLine, self).onchange_product_id()
        if self.product_id:
            self.cod_proveedor = self.get_codigo_proveedor()
            self.ean13 = self.product_id.ean13

    @api.onchange('ean13')
    def onchange_ean13(self):
        if self.ean13 and not self.product_id:
            product_id = self.env['product.product'].search([('ean13', '=', self.ean13)], limit=1)
            if product_id:
                self.product_id = product_id.id
                self.onchange_product_id()
