# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import datetime, time
from dateutil.relativedelta import relativedelta

from odoo import fields, models, api
from odoo.exceptions import UserError


class KardexValorizadoWizard(models.TransientModel):
    _name = 'kardex.valorizado.wizard'
    _description = 'Kardex valorizado'

    fch_inicio = fields.Date(string='Fecha inicio')
    fch_fin = fields.Date(string='Fecha fin')
    tipo_producto = fields.Selection(selection=[
        ('todos', 'Todos los productos'),
        ('especifico', 'Productos específicos'),
    ], string='Tipo producto', default='todos')
    product_ids = fields.Many2many(
        comodel_name='product.product',
        string='Productos específicos',
    )
    tipo_categoria = fields.Selection(selection=[
        ('todos', 'Todas las categorias'),
        ('especifico', 'Categorías específicas'),
    ], string='Tipo categoría', default='todos')
    categoria_ids = fields.Many2many(
        comodel_name='product.category',
        string='Categorías específicas',
    )
    tipo_almacen = fields.Selection(selection=[
        ('todos', 'Todos las almacenes'),
        ('especifico', 'Almacén específico'),
    ], string='Tipo almacén', default='todos')
    almacen_id = fields.Many2one(
        comodel_name='stock.warehouse',
        string='Almacén específico',
    )
    filecontent = fields.Binary(string='Archivo')

    def generar_kardex(self):
        if self.fch_inicio > self.fch_fin:
            raise UserError('La fecha de inicio no puede ser mayor que la fecha fin')

        dominio = []
        if self.tipo_producto == 'especifico':
            dominio.append(('id', 'in', self.product_ids.ids))
        if self.tipo_categoria == 'especifico':
            dominio.append(('categ_id', 'child_of', self.categoria_ids.ids))
        product_ids = self.env['product.product'].search(dominio)
        fch_inicio = datetime.combine(self.fch_inicio, time(5, 0, 0))
        fch_fin = datetime.combine(self.fch_fin + relativedelta(days=1), time(5, 0, 0))
        dominio_move = [
            ('create_date', '>=', fch_inicio),
            ('create_date', '<=', fch_fin),
            ('product_id.type', '=', 'product'),
            ('state', '!=', 'cancel'),
            ('picking_type_id.code', 'in', [False, 'incoming', 'outgoing']),
        ]
        dominio_valuation = [
            ('create_date', '>=', fch_inicio),
            ('create_date', '<=', fch_fin),
            ('product_id.type', '=', 'product'),
        ]
        if self.tipo_almacen == 'especifico':
            fch_inicio_prev = fch_inicio - relativedelta(days=1)
            quantities = product_ids.with_context(warehouse=self.almacen_id.id)._compute_quantities_dict(lot_id=None, owner_id=None, package_id=None, from_date=None, to_date=fch_inicio_prev)
            location_ids = self.env['stock.location'].search([('location_id', 'child_of', self.almacen_id.view_location_id.id)])
            dominio_valuation.append('|')
            dominio_valuation.append(('stock_move_id.location_id', 'in', location_ids.ids))
            dominio_valuation.append(('stock_move_id.location_dest_id', 'in', location_ids.ids))
            dominio_move.append('|')
            dominio_move.append(('location_id', 'in', location_ids.ids))
            dominio_move.append(('location_dest_id', 'in', location_ids.ids))
        else:
            fch_inicio_prev = fch_inicio - relativedelta(days=1)
            quantities = product_ids._compute_quantities_dict(lot_id=None, owner_id=None, package_id=None,
                                                              from_date=None, to_date=fch_inicio_prev)

        valuation_layer_ids = self.env['stock.valuation.layer'].search(dominio_valuation)
        move_ids = self.env['stock.move'].search(dominio_move) - valuation_layer_ids.mapped('stock_move_id')

        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 18,
            'bold': True,
        })
        cabecera_style = wb.add_format({
            'bold': True,
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
        })
        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
        })
        subtotal_style = wb.add_format({
            'bold': True,
            'top': 2,
            'bottom': 2,
        })
        subtotal_fondo_style = wb.add_format({
            'bold': True,
            'top': 2,
            'bottom': 2,
            'bg_color': '#BDD7EE',
            'num_format': '0.00',
        })
        num_style = wb.add_format({
            'num_format': '0.00',
        })
        num_fondo_style = wb.add_format({
            'bg_color': '#BDD7EE',
            'num_format': '0.00',
        })
        negrita_style = wb.add_format({
            'bold': True,
        })

        ws.write(0, 0, 'Kardex valorizado', titulo_style)

        ws.merge_range("A3:C3", "PRODUCTO", cabecera_style)
        # ws.write(3, 0, 'COD. PRODUCTO', cabecera_style)
        # ws.write(3, 1, 'CATEGORIA', cabecera_style)
        ws.write(3, 0, 'DESCRIPCION', cabecera_style)
        ws.write(3, 1, 'U. MEDIDA', cabecera_style)
        ws.write(3, 2, 'LOTE', cabecera_style)
        ws.write("D3:D4", 'GUÍA REMISIÓN', cabecera_style)
        ws.write("E3:E4", 'RAZÓN SOCIAL CLIENTE', cabecera_style)
        ws.write("F3:F4", 'RUC CLIENTE', cabecera_style)
        ws.merge_range("G3:G4", 'TRASLADO', cabecera_style)
        # ws.merge_range("F3:F4", 'PP', cabecera_style)
        ws.merge_range("H3:H4", 'FECHA', cabecera_style)
        ws.merge_range("I3:I4", 'CONCEPTO', cabecera_style)
        ws.merge_range("J3:L3", "DOCUMENTO", cabecera_style)
        ws.write(3, 9, 'T/D', cabecera_style)
        ws.write(3, 10, 'SERIE', cabecera_style)
        ws.write(3, 11, 'NUM. DOC.', cabecera_style)
        ws.merge_range("M3:M4", 'C. UNIT.', cabecera_style)
        ws.merge_range("N3:O3", 'INGRESOS', cabecera_style)
        ws.write(3, 13, 'UNIDADES', cabecera_style)
        ws.write(3, 14, 'COSTO TOTAL', cabecera_style)  # Originalmente US$
        ws.merge_range("P3:Q3", 'SALIDAS', cabecera_style)
        ws.write(3, 15, 'UNIDADES', cabecera_style)
        ws.write(3, 16, 'COSTO TOTAL', cabecera_style)  # Originalmente US$
        ws.merge_range("R3:S3", 'SALDOS', cabecera_style)
        ws.write(3, 17, 'UNIDADES', cabecera_style)
        ws.write(3, 18, 'COSTO TOTAL', cabecera_style)  # Originalmente US$
        ws.write(3, 19, 'COSTO PROM.', cabecera_style)

        num2 = 0

        for num, product_id in enumerate(product_ids):
            saldo_unidades = 0
            saldo_costo = 0
            pu_prom = 0
            saldo_costo_unitario = 0
            if product_id.id in quantities:
                saldo_unidades = quantities[product_id.id]['qty_available']

            valuation_filtered_ids = valuation_layer_ids.filtered(lambda x: x.product_id == product_id).sorted('id')
            move_filtered_ids = move_ids.filtered(lambda x: x.product_id == product_id).sorted('id')
            move_total_ids = (valuation_filtered_ids.mapped('stock_move_id') | move_filtered_ids).sorted('id')

            valuation_anterior_id = self.env['stock.valuation.layer'].sudo().search([
                ('create_date', '<', fch_inicio),
                ('product_id', '=', product_id.id),
            ], order='create_date desc', limit=1)
            print(valuation_anterior_id)
            if valuation_anterior_id:
                saldo_costo_unitario = valuation_anterior_id.unit_cost
                if saldo_costo_unitario == 0.0 and valuation_anterior_id.quantity != 0:
                    saldo_costo_unitario = valuation_anterior_id.value / valuation_anterior_id.quantity

                saldo_costo = saldo_costo_unitario * saldo_unidades
                pu_prom = saldo_costo_unitario

                print(
                    f"Producto: {product_id.name}, Valuation ID: {valuation_anterior_id.id}, Costo Unitario: {saldo_costo_unitario}, Saldo Costo: {saldo_costo}, Value: {valuation_anterior_id.value}, Quantity: {valuation_anterior_id.quantity}")

            ws.write(4 + num + num2, 0, product_id.name)  # DESCRIPCION
            ws.write(4 + num + num2, 1, product_id.uom_id.name)  # U. MEDIDA
            ws.write(4 + num + num2, 2, '')  # U. MEDIDA
            ws.write(4 + num + num2, 3, '')  # LOTE
            ws.write(4 + num + num2, 4, '')  # U. MEDIDA
            ws.write(4 + num + num2, 5, '')  # U. MEDIDA
            ws.write(4 + num + num2, 6, '')  # TRASLADO
            # ws.write(4 + num + num2, 5, '')  # PP
            ws.write(4 + num + num2, 7, self.fch_inicio, fch_style)  # FECHA
            ws.write(4 + num + num2, 8, 'Saldo Anterior', negrita_style)  # CONCEPTO
            ws.write(4 + num + num2, 9, '')  # T/D
            ws.write(4 + num + num2, 10, '')  # SERIE
            ws.write(4 + num + num2, 11, '')  # NUM. DOC.
            ws.write(4 + num + num2, 12, '')  # C. UNIT. US$
            ws.write(4 + num + num2, 13, '')  # I. UNIDADES
            ws.write(4 + num + num2, 14, '', num_fondo_style)  # I. US$
            ws.write(4 + num + num2, 15, '')  # S. UNIDADES
            ws.write(4 + num + num2, 16, '', num_fondo_style)  # S. US$
            print(
                f"Producto: {product_id.name}, Saldo Unidades: {saldo_unidades}, Saldo Costo: {saldo_costo}, Costo Unitario: {pu_prom}")
            ws.write(4 + num + num2, 17, saldo_unidades, num_fondo_style)  # S. UNIDADES
            ws.write(4 + num + num2, 18, saldo_costo, num_fondo_style)  # S. US$
            ws.write(4 + num + num2, 19, pu_prom, num_fondo_style)  # PU PROM.

            tot_ingreso_unidades = 0
            tot_ingreso_costo = 0
            tot_salida_unidades = 0
            tot_salida_costo = 0
            tot_saldo_unidades = saldo_unidades
            tot_saldo_costo = saldo_costo
            # if valuation_filtered_ids:
            if move_total_ids:
                correlativo = 0
                num2 += 1
                costo_unitario_anterior = saldo_costo_unitario
                # for correlativo, valuation_filtered_id in enumerate(valuation_filtered_ids):
                for correlativo, move_total_id in enumerate(move_total_ids):
                    valuation_fil_id = valuation_filtered_ids.filtered(
                        lambda x: x.stock_move_id == move_total_id
                    )
                    if valuation_fil_id:
                        if len(valuation_fil_id) > 1:
                            valuation_fil_id = valuation_fil_id[-1]
                        costo_unitario_anterior = costo_unitario = valuation_fil_id.unit_cost
                    else:
                        costo_unitario = costo_unitario_anterior
                    concepto = 'Ajuste de inventario'
                    td = ''
                    ingreso_unidades = ''
                    ingreso_costo = ''
                    salida_unidades = ''
                    salida_costo = ''
                    pp = ''
                    serie = ''
                    num_doc = ''

                    if move_total_id.sale_line_id:
                        concepto = 'Consumo - Salida'
                        td = '09'
                        pp = move_total_id.sale_line_id.order_id.analytic_account_id.name if move_total_id.sale_line_id.order_id.analytic_account_id else ''
                        if move_total_id.sale_line_id.invoice_lines:
                            ref = move_total_id.sale_line_id.invoice_lines[0].move_id.name
                            if '-' in ref:
                                serie = ref.split('-')[0]
                                num_doc = ref.split('-')[1]
                            else:
                                num_doc = ref

                    elif move_total_id.purchase_line_id:
                        concepto = 'Compras'
                        td = '01'
                        pp = move_total_id.purchase_line_id.order_id.account_analytic_id.name if move_total_id.purchase_line_id.order_id.account_analytic_id else ''
                        if move_total_id.purchase_line_id.invoice_lines:
                            ref = move_total_id.purchase_line_id.invoice_lines[0].move_id.ref
                            if ref:
                                if '-' in ref:
                                    serie = ref.split('-')[0]
                                    num_doc = ref.split('-')[1]
                                else:
                                    num_doc = ref

                    if valuation_fil_id:
                        if valuation_fil_id.quantity > 0:
                            ingreso_unidades = valuation_fil_id.quantity
                            ingreso_costo = valuation_fil_id.quantity * costo_unitario
                            tot_ingreso_unidades += valuation_fil_id.quantity
                            tot_ingreso_costo += valuation_fil_id.quantity * costo_unitario

                        if valuation_fil_id.quantity < 0:
                            salida_unidades = abs(valuation_fil_id.quantity)
                            salida_costo = -abs(valuation_fil_id.quantity * costo_unitario)
                            tot_salida_unidades += abs(valuation_fil_id.quantity)
                            tot_salida_costo += abs(valuation_fil_id.quantity) * costo_unitario
                            #tot_salida_costo = abs(tot_salida_costo)

                    elif move_total_id.picking_type_id:
                        if move_total_id.picking_id.id == 4959:
                            print('entro')
                        if move_total_id.picking_type_id.code == 'outgoing':
                            salida_unidades = abs(move_total_id.product_uom_qty)
                            salida_costo = abs(move_total_id.product_uom_qty * costo_unitario)
                            tot_salida_unidades += abs(move_total_id.product_uom_qty)
                            tot_salida_costo += abs(move_total_id.product_uom_qty) * costo_unitario
                        if move_total_id.picking_type_id.code == 'incoming':
                            ingreso_unidades = move_total_id.product_uom_qty
                            ingreso_costo = move_total_id.product_uom_qty * costo_unitario
                            tot_ingreso_unidades += move_total_id.product_uom_qty
                            tot_ingreso_costo += move_total_id.product_uom_qty * costo_unitario
                            tot_salida_costo = abs(tot_salida_costo)

                    tot_saldo_unidades += saldo_unidades + tot_ingreso_unidades - tot_salida_unidades
                    tot_saldo_costo += saldo_costo + tot_ingreso_costo + tot_salida_costo

                    # ws.write(4 + num + num2 + correlativo, 0, '')  # COD. PRODUCTO
                    # ws.write(4 + num + num2 + correlativo, 1, '')  # CATEGORIA
                    ws.write(4 + num + num2 + correlativo, 0, '')  # DESCRIPCION
                    ws.write(4 + num + num2 + correlativo, 1, '')  # U. MEDIDA
                    #ws.write(4 + num + num2 + correlativo, 2, '')  # LOTES
                    lotes = ', '.join(move_total_id.move_line_ids.mapped('lot_id.name'))
                    ws.write(4 + num + num2 + correlativo, 2, lotes if lotes else '')  # LOTES

                    ws.write(4 + num + num2 + correlativo, 3, move_total_id.picking_id.l10n_pe_edi_picking_name if move_total_id.picking_id.l10n_pe_edi_picking_name else move_total_id.picking_id.name or '')  # TRASLADO
                    ws.write(4 + num + num2 + correlativo, 4,
                             move_total_id.picking_id.partner_id.parent_id.name if move_total_id.picking_id.partner_id and move_total_id.picking_id.partner_id.parent_id
                             else move_total_id.picking_id.partner_id.name if move_total_id.picking_id.partner_id
                             else '', num_style)  # Cliente
                    ws.write(4 + num + num2 + correlativo, 5,
                             move_total_id.picking_id.partner_id.vat if move_total_id.picking_id.partner_id.vat else '', num_style)  # RUC
                    ws.write(4 + num + num2 + correlativo, 6,
                             move_total_id.picking_id.name if move_total_id.picking_id else '',
                             num_style)  # Guía de Remisión
                    # ws.write(4 + num + num2 + correlativo, 5, pp)  # PP
                    ws.write(4 + num + num2 + correlativo, 7, (move_total_id.create_date - relativedelta(hours=5)).date(), fch_style)  # FECHA
                    ws.write(4 + num + num2 + correlativo, 8, concepto)  # CONCEPTO
                    ws.write(4 + num + num2 + correlativo, 9, td)  # T/D
                    ws.write(4 + num + num2 + correlativo, 10, serie)  # SERIE
                    ws.write(4 + num + num2 + correlativo, 11, num_doc)  # NUM. DOC.
                    ws.write(4 + num + num2 + correlativo, 12, costo_unitario, num_style)  # C. UNIT.
                    ws.write(4 + num + num2 + correlativo, 13, ingreso_unidades, num_style)  #RGD I. UNIDADES INGRESO
                    ws.write(4 + num + num2 + correlativo, 14, ingreso_costo, num_fondo_style)  #RGD I. INGRESO
                    ws.write(4 + num + num2 + correlativo, 15, salida_unidades, num_style)  #RGD S. UNIDADES SALIDA
                    ws.write(4 + num + num2 + correlativo, 16, salida_costo , num_fondo_style)  # RGD S. SALIDA
                    ws.write(4 + num + num2 + correlativo, 17, saldo_unidades + tot_ingreso_unidades - tot_salida_unidades, num_fondo_style)  # S. UNIDADES
                    ws.write(4 + num + num2 + correlativo, 18, saldo_costo + tot_ingreso_costo + tot_salida_costo, num_fondo_style)  # S. US$
                    ws.write(4 + num + num2 + correlativo, 19, costo_unitario_anterior, num_fondo_style)  # PU PROM.

                num2 += correlativo

            num2 += 1
            # ws.write(4 + num + num2, 0, '')  # COD. PRODUCTO
            # ws.write(4 + num + num2, 1, '')  # CATEGORIA
            ws.write(4 + num + num2, 0, '')  # DESCRIPCION
            ws.write(4 + num + num2, 1, '')  # U. MEDIDA
            ws.write(4 + num + num2, 2, '')  # U. MEDIDA
            ws.write(4 + num + num2, 3, '')  # U. MEDIDA
            ws.write(4 + num + num2, 4, '')  # U. MEDIDA
            ws.write(4 + num + num2, 5, '')  # U. MEDIDA
            ws.write(4 + num + num2, 6, '')  # TRASLADO
            # ws.write(4 + num + num2, 5, '')  # PP
            ws.write(4 + num + num2, 7, '')  # FECHA
            ws.write(4 + num + num2, 8, '')  # CONCEPTO
            ws.write(4 + num + num2, 9, '')  # T/D
            ws.write(4 + num + num2, 10, '')  # SERIE
            ws.write(4 + num + num2, 11, 'Subtotal', subtotal_style)  # NUM. DOC.
            ws.write(4 + num + num2, 12, '', subtotal_style)  # C. UNIT. US$
            ws.write(4 + num + num2, 13, tot_ingreso_unidades, subtotal_fondo_style)  # I. UNIDADES
            ws.write(4 + num + num2, 14, tot_ingreso_costo, subtotal_fondo_style)  # I. MONT
            ws.write(4 + num + num2, 15, tot_salida_unidades, subtotal_fondo_style)  # S. UNIDADES
            ws.write(4 + num + num2, 16, tot_salida_costo, subtotal_fondo_style)  # S. MONTO
            ws.write(4 + num + num2, 17, tot_saldo_unidades, subtotal_fondo_style)  # S. UNIDADES
            ws.write(4 + num + num2, 18, tot_saldo_costo, subtotal_fondo_style)  # S. US$
            ws.write(4 + num + num2, 19, saldo_costo_unitario, num_fondo_style)  # PU PROM.

        ws.set_column('A:A', 85)
        ws.set_column('B:B', 30)
        ws.set_column('C:C', 30)
        ws.set_column('D:D', 13)
        ws.set_column('E:E', 25)
        ws.set_column('F:H', 10)
        ws.set_column('I:I', 10)
        ws.set_column('J:J', 10)
        ws.set_column('K:K', 12)
        ws.set_column('L:R', 10)
        ws.set_column('T:T', 10)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            self.filecontent = base64.b64encode(data)
            filename_field = ('Kardex_valorizado_{0}_{1}'.format(self.fch_inicio, self.fch_fin))

            if self.filecontent:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=kardex.valorizado.wizard'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            self.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')



