# -*- coding: utf-8 -*-

import math
import dateutil.parser
import io
import xlsxwriter
import base64
import logging

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api
from odoo.tools.misc import format_date
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)

MESES = {
    1: 'ENE',
    2: 'FEB',
    3: 'MAR',
    4: 'ABR',
    5: 'MAY',
    6: 'JUN',
    7: 'JUL',
    8: 'AGO',
    9: 'SEP',
    10: 'OCT',
    11: 'NOV',
    12: 'DIC',
}


class OrdenImportacion(models.Model):
    _name = 'orden.importacion'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Número',
        default='Nuevo',
        copy=False,
    )
    nota_entrada = fields.Char(
        string='Nota de entrada',
        copy=False,
    )
    centro_costo = fields.Char(string='Centro de costo')
    num_documento = fields.Char(string='Nº de documento')
    fch_ingreso_alm = fields.Date(string='Fecha de ingreso almacén')
    partner_ids = fields.Many2many(
        comodel_name='res.partner',
        string='Proveedor(es)',
        domain=[('es_proveedor', '=', True)]
    )
    orden_pago = fields.Char(string='N° orden de pago (RRR)')
    declaracion = fields.Char(string='N° declaración')
    fch_dua_dam = fields.Date(string='Fecha DUA/DAM')
    tipo_cambio = fields.Float(string='T/Cambio SUNAT', digits=(12, 3))
    flete = fields.Float(string='Flete (USD)')
    seguro = fields.Float(string='Seguro (USD)')
    suma = fields.Float(string='Suma (USD)')
    orden_compra_ids = fields.One2many(
        comodel_name='costeo.line',
        inverse_name='orden_importacion_id',
        string='Costeo',
        readonly=False,
    )
    # costeo_line_ids = fields.One2many(
    #     comodel_name='costeo.line',
    #     inverse_name='orden_importacion_id',
    #     string='Costeo',
    #     compute='_compute_costeo_values',
    #     store=True,
    # )

    costeo_line_ids = fields.One2many(
        comodel_name='costeo.line',
        inverse_name='orden_importacion_id',
        string='Costeo',
    )
    gasto_line_ids = fields.One2many(
        comodel_name='gasto.line',
        inverse_name='orden_importacion_id',
        string='Gastos',
    )
    state = fields.Selection(selection=[
        ('emitida', 'Emitida'),
        ('aprobada', 'Aprobada'),
        ('en preparacion', 'En preparación'),
        ('despachada por origen', 'Despachada por origen'),
        ('en freight forward', 'En freight forward'),
        ('en puerto de origen', 'En puerto de origen'),
        ('en transito', 'En tránsito'),
        ('en puerto de destino', 'En puerto de destino'),
        ('en proceso aduanas', 'En proceso aduanas'),
        ('en transito a almacen', 'En transito a almacén'),
        ('recibida en almacen', 'Recibida en almacén'),
    ], default='emitida', string='Estado')
    naviera_id = fields.Many2one(
        comodel_name='naviera',
        string='Naviera',
    )
    booking = fields.Char(string='Nº Booking')
    fch_est_salida = fields.Date(string='Fch estimada salida')
    fch_est_llegada = fields.Date(string='Fch estimada llegada')
    pais_origen = fields.Selection(selection=[
        ('EEUU', 'EEUU'),
        ('Mexico', 'México'),
        ('Canada', 'Canadá'),
        ('Costa Rica', 'Costa Rica'),
        ('Turquia', 'Turquía'),
        ('Chile', 'Chile'),
    ], string='País origen')
    puerto_origen = fields.Selection(selection=[
        ('Miami', 'Miami'),
        ('Manzanillo', 'Manzanillo'),
        ('Puerto Caldera', 'Puerto Caldera'),
        ('Gemlik', 'Gemlik'),
        ('San Antonio', 'San Antonio'),
    ],string='Puerto carga')
    agente_carga = fields.Char(string='Agente de carga')
    # orden_compra_ids = fields.One2many(
    #     comodel_name='orden.compra',
    #     inverse_name='orden_importacion_id',
    #     string='Purchase Orders',
    # )
    check_list_line_ids = fields.One2many(
        comodel_name='check.list.line',
        inverse_name='orden_importacion_id',
        string='Check List',
    )
    actualizar_gastos = fields.Boolean(
        string='Actualizar gastos',
        compute='_compute_actualizar_gastos'
    )
    fch_aprobacion = fields.Date(string='Fecha de aprobación')

    # fob_dic = {
    #     "ACTII POPCORN MICRO SABOR NATURAL 80 G (MEX)" :  13267.80,
    #     "ACTII POPCORN MICRO SAB MANTEQ 80G (MEX)" : 13267.80,
    #     "ACTII POPCORN MICRO SABOR MANT XTRA 80G(MEX)" : 6633.9,
    #     "HUNTS SALSA BBQ ORIG 360G (MEX)" :  1848.00,
    #     "HUNTS SALSA BBQ CHIPOTLE 350G" :  1848.00,
    #     "ACT II POP CORN RTE CARAMELO X175 GR" : 468,
    #     "ACT II POP CORN RTE CARAMELO X95 GR" : 546,
    #     "ACT II POP CORN RTE QUESO CHEDDAR X 45 GR" : 546,
    #     "[100655932] ACTII POPCORN MICRO SAB QUESO XTREMO 89G" : 634.40,
    #     "[100655931] ACTII POPCORN MICRO SAB QUESO JALAPEÑO 89G" : 634.40
    # }

    ad_valorem = fields.Float(string='Ad Valorem')

    @api.depends('gasto_line_ids.costo_total', 'costeo_line_ids')
    def _compute_costeo_values(self):
        for record in self:
            total_costo_total = (sum(record.gasto_line_ids.mapped('costo_total')))

            for line in record.costeo_line_ids:
                if line.desaduanaje_prorrateo:
                    line.desaduanaje_importe = round(total_costo_total * (line.desaduanaje_prorrateo / 100), 2)
                else:
                    line.desaduanaje_importe = 0

    def calcular_costeo_values(self):
        print('ingrersa a copsteos')
        for record in self:
            total_costo_total = round(sum(record.gasto_line_ids.mapped('costo_total')), 2)
            fob_total = round(sum(record.orden_compra_ids.mapped('total_monto')), 2)

            for line in record.costeo_line_ids:
                if fob_total > 0:
                    prorrateo = ((line.fob / fob_total) * 100)
                    flete = round((prorrateo * record.flete) / 100, 2)
                    seguro = round((prorrateo * record.seguro) / 100, 2)
                    ad_valorem = round((prorrateo * record.ad_valorem) / 100, 2)
                    cif = round(line.fob + flete + seguro, 2)
                    line.update({
                        'prorrateo': prorrateo,
                        'flete': flete,
                        'seguro': seguro,
                        'ad_valoren_importe': ad_valorem,
                        'valor_cif': cif,
                        'landed_usd': cif,
                    })

                    landed_pen = cif * record.tipo_cambio
                    line.landed_pen = landed_pen

                landed_pen_total = sum(record.costeo_line_ids.mapped('landed_pen'))
                if landed_pen_total > 0:
                    desaduanaje_prorrateo = round((line.landed_pen / landed_pen_total) * 100, 2)
                    line.desaduanaje_prorrateo = desaduanaje_prorrateo
                    line.desaduanaje_importe = round((desaduanaje_prorrateo / 100) * total_costo_total, 2)

                costo_total = round(line.landed_pen + line.desaduanaje_importe, 2)
                line.costo_total = costo_total
                line.costo_unitario = round(costo_total / line.cantidad, 2) if line.cantidad else 0


    @api.onchange('orden_compra_ids', 'gasto_line_ids', 'tipo_cambio', 'flete', 'seguro')
    def _onchange_recalcular_costeo(self):
        for record in self:
            record.calcular_costeo_values()

    def action_recalcular_costeo(self):
        self.calcular_costeo_values()
        self.onchange_costeo_line_ids()


    @api.depends('orden_compra_ids')
    def _compute_actualizar_gastos(self):
        for record in self:
            _logger.info("Inicio del cálculo de gastos para: %s", record.name)

            purchase_ids = self.env['purchase.order'].search([('importacion_id', '=', record.id)])
            if not purchase_ids:
                _logger.info("No se encontraron órdenes de compra relacionadas para: %s", record.name)
                record.actualizar_gastos = False
                continue

            invoice_ids = purchase_ids.mapped('invoice_ids')
            if not invoice_ids:
                _logger.info("No se encontraron facturas asociadas para las órdenes de compra de: %s", record.name)
                record.actualizar_gastos = False
                continue

            record.gasto_line_ids.filtered(lambda x: x.move_id.id not in invoice_ids.ids).unlink()

            data = []
            for invoice in invoice_ids:
                partner = invoice.partner_id
                currency = invoice.currency_id
                importe = invoice.amount_total
                tipo_cambio = invoice.rate_pe or 1.0
                costo_total = importe * tipo_cambio if currency.id == self.env.ref('base.USD').id else importe

                if not record.gasto_line_ids.filtered(lambda x: x.partner_id == partner and x.move_id == invoice):
                    data.append((0, 0, {
                        'partner_id': partner.id,
                        'vat': partner.vat,
                        'move_id': invoice.id,
                        'fecha': invoice.date,
                        'tipo_cambio': tipo_cambio,
                        'currency_id': currency.id,
                        'importe': importe,
                        'costo_total': costo_total,
                    }))

            if data:
                record.gasto_line_ids = data
                record.actualizar_gastos = True
            else:
                record.actualizar_gastos = False

            record.onchange_costeo_line_ids()

            _logger.info("Líneas de gasto finalizadas para %s: %s", record.name, record.gasto_line_ids)

    @api.model
    def default_get(self, fields):
        result = super(OrdenImportacion, self).default_get(fields)
        result['check_list_line_ids'] = [
            (0, 0, {
                'display_type': 'line_section',
                'name': 'Etapa 1',
            }),
            (0, 0, {
                'name': 'Orden de Compra',
            }),
            (0, 0, {
                'name': 'Proforma Invoice',
            }),
            (0, 0, {
                'name': 'Commercial Invoice (Factura Comercial)',
            }),
            (0, 0, {
                'name': 'Packing List',
            }),
            (0, 0, {
                'name': 'Bill of Lading',
            }),
            (0, 0, {
                'name': 'Aplicación de seguro',
            }),
            (0, 0, {
                'name': 'Certificados de Fecha de Vencimiento',
            }),
            (0, 0, {
                'name': 'Certificados de Origen',
            }),
            (0, 0, {
                'name': 'Certificados de Análisis',
            }),
            (0, 0, {
                'display_type': 'line_section',
                'name': 'Etapa 2',
            }),
            (0, 0, {
                'name': 'Traducción de Factura Comercial',
            }),
            (0, 0, {
                'name': 'Declaración de Registros Sanitarios',
            }),
            (0, 0, {
                'name': 'Declaración de Fechas de Vencimiento',
            }),
            (0, 0, {
                'name': 'Certificados de origen (Declaración Jurada)',
            }),
            (0, 0, {
                'display_type': 'line_section',
                'name': 'Etapa 3',
            }),
            (0, 0, {
                'name': 'DUA',
            }),
            (0, 0, {
                'name': 'Liquidación de Impuestos',
            }),
            (0, 0, {
                'name': 'Guías de Remisión Transporte (De Aduanas a Almacén)',
            }),
            (0, 0, {
                'display_type': 'line_section',
                'name': 'Naviera',
            }),
            (0, 0, {
                'name': 'Aviso de Llegada',
            }),
            (0, 0, {
                'name': 'Visto Bueno',
            }),
            (0, 0, {
                'name': 'Pagos de Manipuleo de Grúa',
            }),
        ]
        return result

    def write(self, vals):
        if vals.get('state') and vals['state'] == 'aprobada' and not self.fch_aprobacion:
            vals['fch_aprobacion'] = fields.Date.context_today(self)
        return super(OrdenImportacion, self).write(vals)

    # @api.onchange('orden_compra_ids')
    # def onchange_orden_compra_ids(self):
    #     data = [(5, 0, 0)]
    #     for orden_compra_id in self.orden_compra_ids:
    #         if orden_compra_id.cantidad and orden_compra_id.product_id and orden_compra_id.precio_unitario:
    #             data.append((0, 0, {
    #                 'cantidad': orden_compra_id.cantidad,
    #                 'product_id': orden_compra_id.product_id.id,
    #                 'fob': orden_compra_id.precio_unitario,
    #             }))
    #     self.costeo_line_ids = data
    #     for line in self.costeo_line_ids:
    #         line.onchange_product_id()
    #         line.onchange_unidades()
    #     self.onchange_costeo_line_ids()

    # FOB - Prorateo - Flete - Seguro - Valor CIF - Consto Landed - Desaduanaje - Costo Total - consto unitario
    # costeo_line_ids : Estos son los valores del arbol -- fob_dic - orden_compra_ids


    @api.onchange('costeo_line_ids', 'gasto_line_ids', 'orden_compra_ids')
    def onchange_costeo_line_ids(self):
        print('ingresa al onchange de costeo')
        self.calcular_costeo_values()
        self._compute_costeo_values()
        self.suma = round(self.flete + self.seguro, 2)
        fob_total = round(sum(self.orden_compra_ids.mapped('total_monto')), 2)
        desaduanaje_total = round(sum(self.gasto_line_ids.mapped('costo_total')), 2)
        i = 0
        y = 0
        if fob_total:
            for line in self.costeo_line_ids:
                line.fob = round(self.orden_compra_ids[i].total_monto, 2)
                fob = line.fob
                line.prorrateo = self.my_round((fob / fob_total) * 100, 3) if fob_total else 0
                flete = round((line.prorrateo * self.flete) / 100, 2)
                seguro = round((line.prorrateo * self.seguro) / 100, 2)
                ad_valorem = round((line.prorrateo * self.ad_valorem) / 100, 2)
                cif = round(fob + flete + seguro, 2)
                line.flete = flete
                line.seguro = seguro
                line.valor_cif = cif
                cif_adv = ad_valorem + cif
                line.landed_usd = cif_adv
                landed_pen = round(cif_adv * self.tipo_cambio, 2)
                line.landed_pen = landed_pen
                i += 1
            landed_pen_total = round(sum(self.costeo_line_ids.mapped('landed_pen')), 2)
            for line in self.costeo_line_ids:
                line.unidades = int(self.orden_compra_ids[y].cantidad * self.orden_compra_ids[y].empaque)
                landed_pen = line.landed_pen
                aduanaje_prorrateo = (landed_pen / landed_pen_total) * 100 if landed_pen_total else 0
                line.desaduanaje_prorrateo = aduanaje_prorrateo
                print(line.desaduanaje_importe)
                desaduanaje_importe = round((aduanaje_prorrateo / 100) * desaduanaje_total, 2)
                print(line.desaduanaje_importe)
                line.desaduanaje_importe = desaduanaje_importe
                print(line.desaduanaje_importe)
                costo_total = round(landed_pen + desaduanaje_importe, 2)
                line.costo_total = costo_total
                line.costo_unitario = round(costo_total / line.cantidad, 2) if line.cantidad else 0
                print(line.unidades)
                y += 1

    # @api.onchange('costeo_line_ids', 'gasto_line_ids', 'orden_compra_ids')
    # def onchange_costeo_line_ids(self):
    #     print("Ingreso")
    #     self._compute_costeo_values()
    #     self.suma = self.flete + self.seguro
    #     fob_total = sum(self.orden_compra_ids.mapped('total_monto'))
    #     desaduanaje_total = sum(self.gasto_line_ids.mapped('costo_total'))
    #     i = 0
    #     y = 0
    #     if fob_total:
    #         for line in self.costeo_line_ids:
    #             line.fob = self.orden_compra_ids[i].total_monto
    #             fob = line.fob
    #             line.prorrateo = self.my_round((fob / fob_total) * 100, 0) if fob_total else 0
    #             flete = (line.prorrateo * self.flete) / 100
    #             seguro = (line.prorrateo * self.seguro) / 100
    #             cif = fob + flete + seguro
    #             line.flete = flete
    #             line.seguro = seguro
    #             line.valor_cif = cif
    #             line.landed_usd = cif
    #             landed_pen = cif * self.tipo_cambio
    #             line.landed_pen = landed_pen
    #             i += 1
    #         landed_pen_total = sum(self.costeo_line_ids.mapped('landed_pen'))
    #         for line in self.costeo_line_ids:
    #             line.unidades = int(self.orden_compra_ids[y].cantidad * self.orden_compra_ids[y].empaque)
    #             landed_pen = line.landed_pen
    #             aduanaje_prorrateo = self.my_round((landed_pen / landed_pen_total) * 100, 0) if landed_pen_total else 0
    #             line.desaduanaje_prorrateo = aduanaje_prorrateo
    #             print(line.desaduanaje_importe)
    #             desaduanaje_importe = aduanaje_prorrateo * desaduanaje_total
    #             print(line.desaduanaje_importe)
    #             line.desaduanaje_importe = desaduanaje_importe
    #             print(line.desaduanaje_importe)
    #             costo_total = landed_pen + desaduanaje_importe
    #             line.costo_total = costo_total
    #             line.costo_unitario = costo_total / line.unidades if line.unidades else 0
    #             y += 1

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('orden.importacion')
        return super(OrdenImportacion, self).create(vals_list)

    def abrir_costeo_detallado(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Costeo de productos',
            "views": [[self.env.ref('kmc_custom.orden_importacion_costeo_form_view').id, "form"]],
            'view_mode': 'form',
            'res_model': 'orden.importacion',
            'res_id': self.id,
        }

    def costeo_unitario_download_action(self):
        # Si desean otra fecha de inicio, crear un popup donde elijan la fecha inicio y la reemplazo aqui
        fecha_inicio = dateutil.parser.parse('2023-01-01').date()
        # Si desean otra fecha de fin, crear un popup donde elijan la fecha inicio y la reemplazo aqui
        fecha_fin = fields.Date.context_today(self)
        diferencia = relativedelta(fecha_fin, fecha_inicio)
        meses = diferencia.years * 12 + diferencia.months
        consolidado = {}

        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Century Gothic',
            'font_size': 14,
            'bold': True,
            'underline': 1,
            'align': 'center',
        })
        sub_titulo_style = wb.add_format({
            'font_name': 'Century Gothic',
            'font_size': 9,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#D9E1F2',
            'border': 2,
        })
        cuerpo_style = wb.add_format({
            'font_name': 'Century Gothic',
            'font_size': 11,
            'border': 1,
        })

        importacion_ids = self.env['orden.importacion'].search([
            ('fch_ingreso_alm', '>=', fecha_inicio),
            ('fch_ingreso_alm', '<=', fecha_fin),
        ])
        for importacion_id in importacion_ids:
            for costeo_line_id in importacion_id.costeo_line_ids:
                if costeo_line_id.product_id.id in consolidado:
                    consolidado[costeo_line_id.product_id.id]['costo'][importacion_id.id] = costeo_line_id.costo_unitario
                else:
                    consolidado[costeo_line_id.product_id.id] = {
                        'codigo': costeo_line_id.codigo if costeo_line_id.codigo else '',
                        'nombre': costeo_line_id.product_id.name,
                        'costo': {
                            importacion_id.id: costeo_line_id.costo_unitario,
                        }
                    }

        ws.merge_range('B6:B8', 'N°', sub_titulo_style)
        ws.merge_range('C6:C8', 'CODIGO', sub_titulo_style)
        ws.merge_range('D6:D8', 'NOMBRE DEL PRODUCTO', sub_titulo_style)
        for num, producto in enumerate(consolidado):
            ws.write(8 + num, 1, '{0}'.format(1 + num), cuerpo_style)
            ws.write(8 + num, 2, '{0}'.format(consolidado[producto]['codigo']), cuerpo_style)
            ws.write(8 + num, 3, '{0}'.format(consolidado[producto]['nombre']), cuerpo_style)

        columna = 0
        fecha_hasta = False
        for mes in range(0, meses + 1):
            if mes == 0:
                columna_inicial = columna
            fecha_desde = fecha_inicio + relativedelta(months=mes)
            fecha_hasta = fecha_desde + relativedelta(months=1, days=-1)
            imp_filtrada_ids = importacion_ids.filtered(lambda x: x.fch_ingreso_alm >= fecha_desde and x.fch_ingreso_alm <= fecha_hasta)
            ano = int(mes / 11) * 12
            if mes and mes % 11 == 0:
                if 5 + columna_inicial < 5 + columna - 1:
                    ws.merge_range('{0}6:{1}6'.format(self.num2col(5 + columna_inicial), self.num2col(5 + columna - 1)), '{0}'.format(fecha_desde.year), sub_titulo_style)
                elif 5 + columna_inicial == 5 + columna - 1:
                    ws.write(5, 5 + columna_inicial - 1, '{0}'.format(fecha_desde.year), sub_titulo_style)
                columna_inicial = columna
            if imp_filtrada_ids:
                if len(imp_filtrada_ids) > 1:
                    ws.merge_range("{0}7:{1}7".format(self.num2col(5 + columna), self.num2col(5 + columna + len(imp_filtrada_ids) - 1)), MESES[mes + 1 - ano], sub_titulo_style)
                    for x in range(0, len(imp_filtrada_ids)):
                        ws.write(7, 4 + columna + x, '{0}º'.format(x + 1), sub_titulo_style)
                else:
                    ws.write(6, 4 + columna, MESES[mes + 1 - ano], sub_titulo_style)
                    ws.write(7, 4 + columna, '1º', sub_titulo_style)

                for num, producto in enumerate(consolidado):
                    for num2, imp in enumerate(imp_filtrada_ids):
                        if imp.id in consolidado[producto]['costo']:
                            ws.write(8 + num, 4 + columna + num2, round(consolidado[producto]['costo'][imp.id], 2), cuerpo_style)
                        else:
                            ws.write(8 + num, 4 + columna + num2, '-', cuerpo_style)

                columna += len(imp_filtrada_ids)

        if fecha_hasta and fecha_hasta.month % 12 != 0:
            if 5 + columna_inicial < 5 + columna - 1:
                ws.merge_range('{0}6:{1}6'.format(self.num2col(5 + columna_inicial), self.num2col(5 + columna - 1)), '{0}'.format(fecha_hasta.year), sub_titulo_style)
            elif 5 + columna_inicial == 5 + columna - 1:
                ws.write(5, 5 + columna_inicial - 1, '{0}'.format(fecha_hasta.year), sub_titulo_style)

        ws.merge_range('B3:{0}3'.format(self.num2col(5 + columna - 1)), 'COSTO UNITARIO - PRODUCTOS IMPORTADOS', titulo_style)

        ws.set_column('B:B', 4)
        ws.set_column('C:C', 25)
        ws.set_column('D:D', 65)
        ws.set_column('E:ZZ', 7)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Costeo_unitario_importaciones'

            if temporal_id:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=archivo.temporal'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            temporal_id.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    # Funcion que convierte un número en la letra correspondiente a la columna en Excel
    # Ej. 2 --> "B"
    def num2col(self, n):
        string = ""
        while n > 0:
            n, remainder = divmod(n - 1, 26)
            string = chr(65 + remainder) + string
        return string

    @api.onchange('costeo_line_ids')
    def _onchange_fob(self):
        fobs = self.costeo_line_ids.mapped('fob')
        for f in fobs:
            self.fob = f

    def action_confirmar_costeo(self):
        """
        Actualiza el precio unitario de los productos utilizando una fórmula optimizada y minimizando la carga del servidor.
        """
        if not self.costeo_line_ids:
            return

        product_ids = self.costeo_line_ids.mapped('product_id')
        product_data = {product.id: product for product in product_ids}

        updates = {}
        for line in self.costeo_line_ids:
            product = product_data[line.product_id.id]
            current_qty = product.qty_available
            import_qty = line.cantidad
            import_cost = line.costo_unitario

            if current_qty <= 0 or import_qty <= 0:
                continue

            if current_qty <= import_qty:
                new_avg_cost = import_cost
            else:
                new_avg_cost = (
                                       (product.standard_price * (current_qty - import_qty)) +
                                       (import_cost * import_qty)
                               ) / current_qty

            new_avg_cost = self.my_round(new_avg_cost, 5)

            updates[product.id] = new_avg_cost

        # Escritura en batch para minimizar accesos a la base de datos
        if updates:
            products_to_update = self.env['product.product'].browse(updates.keys())
            for product in products_to_update:
                product.sudo().write({'standard_price': updates[product.id]})


class CosteoLine(models.Model):
    _name = 'costeo.line'

    orden_importacion_id = fields.Many2one(
        comodel_name='orden.importacion',
        string='Orden de importación',
    )
    cantidad = fields.Float(string='Cantidad')
    empaque = fields.Float(string='Empaque')
    unidades = fields.Float(string='Unidades')
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Producto',
    )
    codigo = fields.Char(string='Código SIIGO')
    fob = fields.Float(string='FOB')
    prorrateo = fields.Float(string='Prorrateo (%)', digits=(12, 3))
    flete = fields.Float(string='Flete')
    seguro = fields.Float(string='Seguro')
    valor_cif = fields.Float(string='Valor CIF')
    ad_valoren_tasa = fields.Float(string='Ad Valorem (%)')
    ad_valoren_importe = fields.Float(string='Ad Valorem')
    landed_usd = fields.Float(string='Costo Landed')
    landed_pen = fields.Float(string='Costo Landed')
    desaduanaje_prorrateo = fields.Float(string='Desaduanaje Prorrateo (%)', digits=(12, 2))
    desaduanaje_importe = fields.Float(string='Desaduanaje Importe')
    costo_total = fields.Float(string='Costo Total')
    costo_unitario = fields.Float(string='Costo Unitario')
    currency_usd = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.ref('base.USD'),
    )
    currency_pen = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.ref('base.PEN'),
    )

    # purchase
    precio_unitario = fields.Float(string='Precio unitario', digits=(12, 7))
    total_layers = fields.Float(string='Total layers')
    total_pallets = fields.Integer(string='Total pallets')
    total_cubicaje = fields.Float(string='Total cubicaje')
    total_peso = fields.Float(string='Total peso')
    total_monto = fields.Float(string='Total monto')

    # @api.onchange('costo_unitario')
    # def _onchange_costo_unitario(self):
    #     """Actualizar el costo estándar del producto cuando cambia el costo unitario."""
    #     for line in self:
    #         if line.product_id and line.costo_unitario:
    #             line.product_id.sudo().write({'standard_price': line.costo_unitario})


    @api.onchange('product_id', 'cantidad', 'precio_unitario')
    def _onchange_product_id(self):
        if self.product_id and self.cantidad and self.precio_unitario:
            if self.product_id.caja_pallet:
                total_pallets = int(self.my_round(self.cantidad / self.product_id.caja_pallet, 0))
            else:
                total_pallets = 0
            if self.product_id.caja_layer:
                self.total_layers = self.cantidad / self.product_id.caja_layer
            else:
                self.total_layers = 0
            self.total_pallets = total_pallets
            self.total_cubicaje = self.cantidad * self.product_id.volume
            self.total_peso = self.cantidad * self.product_id.caja_peso
            self.total_monto = self.cantidad * self.precio_unitario

    @api.onchange('cantidad', 'empaque')
    def onchange_unidades(self):
        self.unidades = self.cantidad * self.empaque

    @api.onchange('product_id')
    def onchange_product_id(self):
        self.codigo = self.product_id.cod_kmc

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)



class GastoLine(models.Model):
    _name = 'gasto.line'

    orden_importacion_id = fields.Many2one(
        comodel_name='orden.importacion',
        string='Orden de importación',
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Proveedor',
        domain="[('id', 'in', partner_ids_domain)]",
    )
    vat = fields.Char(string='RUC')
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Gasto',
    )
    move_id = fields.Many2one(
        comodel_name='account.move',
        string='N° de factura',
        domain="[('move_type', 'in', ('in_invoice', 'in_refund')), ('partner_id', '=', partner_id)]",
    )
    fecha = fields.Date(string='Fecha')
    tipo_cambio = fields.Float(string='T/Cambio', digits=(12, 3))
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
    )
    importe = fields.Monetary(string='Importe')
    costo_total = fields.Float(string='Costo Total')
    currency_pen = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.ref('base.PEN').id,
    )
    partner_ids_domain = fields.Many2many(
        comodel_name='res.partner',
        compute='_compute_partner_ids_domain',
        store=False,
    )

    @api.depends('orden_importacion_id')
    def _compute_partner_ids_domain(self):
        for gasto in self:
            if gasto.orden_importacion_id:
                gasto.partner_ids_domain = gasto.orden_importacion_id.partner_ids
            else:
                gasto.partner_ids_domain = False


    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        for gasto in self:
            gasto.vat = self.partner_id.vat

    # @api.onchange('tipo_cambio', 'currency_id', 'importe')
    # def _onchange_costo_total(self):
    #     for gasto in self:
    #         gasto.costo_total = 0
    #         if gasto.importe and gasto.currency_id:
    #             if gasto.currency_id.id == gasto.env.ref('base.USD').id and gasto.tipo_cambio:
    #                 gasto.costo_total = gasto.importe * gasto.tipo_cambio
    #             elif gasto.currency_id.id == gasto.env.ref('base.PEN').id:
    #                 gasto.costo_total = gasto.importe

    @api.onchange('move_id')
    def _onchange_move_id(self):
        if self.move_id:
            factura = self.move_id
            self.fecha = factura.date
            self.tipo_cambio = factura.rate_pe
            self.currency_id = factura.currency_id.id
            self.importe = factura.amount_untaxed if factura.move_type == 'in_invoice' else -1 * factura.amount_untaxed

            if factura.currency_id == self.env.ref('base.USD') and factura.rate_pe:
                self.costo_total = self.importe * self.tipo_cambio
            elif factura.currency_id == self.env.ref('base.PEN'):
                self.costo_total = self.importe


class CheckListLine(models.Model):
    _name = 'check.list.line'

    orden_importacion_id = fields.Many2one(
        comodel_name='orden.importacion',
        string='Orden de importación',
    )
    name = fields.Char(string='Nombre')
    realizado = fields.Boolean(string='Realizado')
    display_type = fields.Selection(selection=[
        ('line_section', 'Sección'),
        ('line_note', 'Nota'),
    ], string='Tipo')

