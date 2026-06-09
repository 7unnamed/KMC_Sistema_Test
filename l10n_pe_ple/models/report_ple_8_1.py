# -*- coding: utf-8 -*-
#Actualizado 04/11/2024 RG
import io
import xlsxwriter
import base64
import math
import dateutil.relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date


class ReportPle81(models.Model):
    _name = 'report.ple.8.1'
    _description = 'FORMATO 8.1: FORMATO DE LLENADO DEL PDT 621'

    name = fields.Char(
        string='Nombre',
        default='/',
    )
    date_from = fields.Date(string='Fecha Desde')
    date_to = fields.Date(
        string='Fecha Hasta',
        compute="_compute_date",
        store=True,
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.company.currency_id,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.user.company_id,
    )
    line_ids = fields.One2many(
        comodel_name='report.ple.8.1.line',
        inverse_name='ple_id',
        string='Detalle del libro',
        readonly=True,
    )

    @api.depends("date_from")
    def _compute_date(self):
        if self.date_from:
            fir_date = self.date_from.replace(day=1)
            d2 = fir_date + dateutil.relativedelta.relativedelta(months=1)
            last_day = d2 - dateutil.relativedelta.relativedelta(days=1)
            self.date_to = last_day
        else:
            self.date_to = False
        return

    @api.model
    def action_create_ple_config(self):
        for line in self.env['res.company'].search([]):
            ple_configuration_id = self.env['ple.configuration'].search([
                ('company_id', '=', line.id),
                ('report_type', '=', '8.1'),
            ])
            if not ple_configuration_id:
                self.env['ple.configuration'].create({
                    'company_id': line.id,
                    'report_type': '8.1',
                })
            else:
                if len(ple_configuration_id) > 1:
                    raise UserError('No puede haber más de una configuración para el PLE 8.1')

    @api.model
    def create(self, vals):
        res = super(ReportPle81, self).create(vals)
        res.update({'name': self.env['ir.sequence'].next_by_code(self._name)})
        return res

    def generar(self):
        ple_configuration_id = self.env['ple.configuration'].search([
            ('company_id', '=', self.env.company.id),
            ('report_type', '=', '8.1'),
        ])
        if not ple_configuration_id:
            raise UserError('No existe configuración para el libro 8.1')

        move_ids = self.env['account.move'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('state', 'in', ['posted']),
            ('journal_id', 'in', ple_configuration_id.journal_ids.ids),
            ('company_id', '=', self.company_id.id),
            # ('currency_id', '=', self.currency_id.id),
            ('move_type', '=', ['in_invoice', 'in_refund']),
            ('tipo_documento_compra.code', 'in', ['01', '03', '05', '07', '08', '12', '13', '14', '91','50']),
            ('name', '!=', '/'),
        ], order='name asc')
        payment_ids = self.env['account.payment'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('state', '=', 'posted'),
            ('payment_type', '=', 'outbound'),
            ('partner_type', '=', 'supplier'),
        ])

        tax_gratuito_ids = self.env['account.tax'].search([
            ('l10n_pe_edi_tax_code', '=', '9996'),
            ('type_tax_use', '=', 'purchase'),
        ])
        if not tax_gratuito_ids:
            raise UserError('No se encontró configurado el Impuesto Gratuito para compras.')

        tax_exonerado_ids = self.env['account.tax'].search([
            ('l10n_pe_edi_tax_code', '=', '9997'),
            ('type_tax_use', '=', 'purchase'),
        ])
        if not tax_exonerado_ids:
            raise UserError('No se encontró configurado el Impuesto Exonerado para compras.')

        tax_inafecto_ids = self.env['account.tax'].search([
            ('l10n_pe_edi_tax_code', '=', '9998'),
            ('type_tax_use', '=', 'purchase'),
        ])
        if not tax_inafecto_ids:
            raise UserError('No se encontró configurado el Impuesto Inafecto para compras.')

        self.line_ids.unlink()
        lineas = []
        sequence = 1
        # mes = '{0:02d}'.format(self.date_from.month)
        for num, move_id in enumerate(move_ids):
            payment_filtrada_ids = payment_ids.filtered(
                lambda x: x.nro_liquidacion == move_id
            )
            fch_det = move_id.fch_detraccion
            num_det = move_id.constancia_detraccion
            comprobante_serie = ''
            comprobante_correlativo = ''
            if move_id.ref and '-' in move_id.ref:
                comprobante_serie = move_id.ref.split('-')[0]
                comprobante_correlativo = move_id.ref.split('-')[1]
            else:
                segmentos = move_id.name.split('/')
                if segmentos:
                    comprobante_serie = '/'.join(segmentos[:-1])
                    comprobante_correlativo = segmentos[-1]

            base_imponible = move_id.amount_untaxed
            igv = move_id.amount_tax
            importe_total = move_id.amount_total
            otro_tributo = move_id.l10n_pe_edi_total_percepcion
            importe_no_gravado = move_id.l10n_pe_edi_amount_unaffected + move_id.l10n_pe_edi_amount_exonerated
            ano_dua = ''

            impuesto_id = move_id.invoice_line_ids[0].tax_ids[0]

            if move_id.tipo_documento_compra.code == '91':
                ano_dua = move_id.invoice_date.year
                if impuesto_id in tax_gratuito_ids:
                    base_imponible = move_id.amount_total
                    importe_no_gravado = move_id.amount_total
                    importe_total = move_id.amount_total
                elif impuesto_id in tax_exonerado_ids:
                    base_imponible = 0
                    importe_no_gravado = move_id.amount_total
                    importe_total = move_id.amount_total
            elif move_id.tipo_documento_compra.code == '13':
                base_imponible = move_id.amount_untaxed
                importe_no_gravado = move_id.amount_untaxed
                importe_total = move_id.amount_untaxed
            elif move_id.tipo_documento_compra.code == '14':
                base_imponible = move_id.amount_untaxed - (move_id.l10n_pe_edi_amount_unaffected + move_id.l10n_pe_edi_amount_exonerated)
                importe_no_gravado = move_id.l10n_pe_edi_amount_unaffected + move_id.l10n_pe_edi_amount_exonerated
                importe_total = move_id.amount_total
            elif move_id.tipo_documento_compra.code == '01':
                if otro_tributo:
                    importe_total = base_imponible + igv + otro_tributo
                if impuesto_id in tax_exonerado_ids:
                    base_imponible = 0
                    importe_no_gravado = move_id.amount_untaxed
                    importe_total = move_id.amount_untaxed
            elif move_id.tipo_documento_compra.code == '50':
                igv = move_id.l10n_pe_edi_amount_exonerated
                base_imponible = 0
                importe_no_gravado = move_id.l10n_pe_edi_amount_unaffected
                importe_total = move_id.amount_total

            tipo_cambio = self.env['res.currency.rate'].search([
                ('currency_id', '=', self.env.ref('base.USD').id),
                ('name', '<=', move_id.invoice_date),
            ], order='name desc', limit=1).rate_pe
            if not tipo_cambio:
                tipo_cambio = 1
            if move_id.currency_id == self.env.ref('base.USD'):
                total_dolares = importe_total
                base_imponible = base_imponible * tipo_cambio
                igv = igv * tipo_cambio
                importe_total = importe_total * tipo_cambio
                otro_tributo = otro_tributo * tipo_cambio
                importe_no_gravado = importe_no_gravado * tipo_cambio
            else:
                total_dolares = importe_total / tipo_cambio

            data = {
                'move_id': move_id.id,
                # 'correlativo': 'RC{0}{1:04d}'.format(mes, num + 1),
                'correlativo': move_id.name,
                'fecha_emision': move_id.invoice_date,
                'fecha_vencimiento': move_id.invoice_date_due if not payment_filtrada_ids else payment_filtrada_ids[0].date,
                'comprobante_tipo': move_id.tipo_documento_compra.code,
                'comprobante_serie': comprobante_serie,
                'comprobante_correlativo': comprobante_correlativo,
                'cliente_tipo_doc': move_id.partner_id.l10n_latam_identification_type_id.l10n_pe_vat_code if move_id.state != 'cancel' else '0',
                'cliente_num_doc': move_id.partner_id.vat if move_id.state != 'cancel' else '0',
                'cliente_nombre': move_id.partner_id.name if move_id.state != 'cancel' else 'ANULADO',
                'base_imponible': base_imponible if move_id.state != 'cancel' else 0,
                'igv': igv if move_id.state != 'cancel'  else 0,
                'importe_total': importe_total,
                'importe_no_gravado': importe_no_gravado,
                'otro_tributo': otro_tributo,
                'tipo_cambio': tipo_cambio,
                'nc_fch': False,
                'nc_tipo': '',
                'nc_serie': '',
                'nc_correlativo': '',
                'fch_det': fch_det,
                'num_det': num_det,
                'por_igv': impuesto_id.amount if move_id.invoice_line_ids[0].tax_ids else 0 if move_id.state != 'cancel' else 0,
                'sequence': sequence,
                'ano_dua': ano_dua,
                'total_dolares': total_dolares,
            }

            if move_id.move_type == 'in_refund':
                data['igv'] = data['igv'] * (-1)
                data['importe_total'] = data['importe_total'] * (-1)
                data['base_imponible'] = data['base_imponible'] * (-1)
                nc_id = move_id.reversed_entry_id
                if nc_id:
                    data['nc_fch'] = nc_id.invoice_date
                    data['nc_tipo'] = nc_id.tipo_documento_compra.code
                    data['nc_serie'] = nc_id.ref.split('-')[0] if '-' in nc_id.ref else ''
                    data['nc_correlativo'] = nc_id.ref.split('-')[1] if '-' in nc_id.ref else ''

            if move_id.tipo_documento_compra.code == '08' and move_id.debit_origin_id:
                data['nc_fch'] = move_id.debit_origin_id.invoice_date
                data['nc_tipo'] = move_id.debit_origin_id.tipo_documento_compra.code
                data['nc_serie'] = move_id.debit_origin_id.ref.split('-')[0] if '-' in move_id.debit_origin_id.ref else ''
                data['nc_correlativo'] = move_id.debit_origin_id.ref.split('-')[1] if '-' in move_id.debit_origin_id.ref else ''

            lineas.append((0, 0, data))
            sequence += 1
        self.write({'line_ids': lineas})

    def descargar_excel(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 11,
            'bold': True,
            'bg_color': '#D9D9D9',
            'align': 'center',
        })
        subtitulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 10,
            'bold': True,
        })
        cabecera_style = wb.add_format({
            'font_name': 'Calibri',
            'font_color': '#FFFFFF',
            'bg_color': '#394746',
            'bold': True,
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'border_color': '#FFFFFF',
        })
        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
            'border': 1,
        })
        data_style = wb.add_format({
            'border': 1,
            'num_format': '#,##0.00',
        })
        tipo_cambio_style = wb.add_format({
            'border': 1,
            'num_format': '#,##0.000',
        })

        ws.merge_range('A2:AD2', 'FORMATO 8.1: "FORMATO DE LLENADO DEL PDT 621"', titulo_style)
        ws.write(2, 0, 'PERÍODO:', subtitulo_style)
        ws.write(2, 1, '{0} AL {1}'.format(format_date(self.env, fields.Date.to_string(self.date_from)), format_date(self.env, fields.Date.to_string(self.date_to))), subtitulo_style)
        ws.write(3, 0, 'RUC:', subtitulo_style)
        ws.write(3, 1, self.env.company.partner_id.vat, subtitulo_style)
        ws.write(4, 0, 'APELLIDOS Y NOMBRES, DENOMINACIÓN O RAZÓN SOCIAL:', subtitulo_style)
        ws.write(4, 3, self.env.company.name, subtitulo_style)

        ws.merge_range('A7:A10', 'NÚMERO CORRELATIVO DEL REGISTRO O CÓDIGO UNICO DE LA OPERACIÓN', cabecera_style)
        ws.merge_range('B7:B10', 'FECHA DE EMISIÓN DEL COMPROBANTE DE PAGO O DOCUMENTO', cabecera_style)
        ws.merge_range('C7:C10', 'FECHA DE VENCIMIENTO O FECHA DE PAGO (1)', cabecera_style)
        ws.merge_range('D7:F8', 'COMPROBANTE DE PAGO O DOCUMENTO', cabecera_style)
        ws.merge_range('D9:D10', 'TIPO (TABLA 10)', cabecera_style)
        ws.merge_range('E9:E10', 'SERIE O CÓDIGO DE LA DEPENDENCIA ADUANERA (TABLA 11)', cabecera_style)
        ws.merge_range('F9:F10', 'AÑO DE EMISIÓN DE LA DUA O DSI', cabecera_style)
        ws.merge_range('G7:G10', 'N° DEL COMPROBANTE DE PAGO', cabecera_style)
        ws.merge_range('H7:J7', 'INFORMACION DEL PROVEEDOR', cabecera_style)
        ws.merge_range('H8:I8', 'DOCUMENTO DE IDENTIDAD', cabecera_style)
        ws.merge_range('H9:H10', 'TIPO (TABLA2)', cabecera_style)
        ws.merge_range('I9:I10', 'NUMERO', cabecera_style)
        ws.merge_range('J8:J10', 'APELLIDOS Y NOMBRES, DENOMINACIÓN O RAZÓN SOCIAL', cabecera_style)
        ws.merge_range('K7:L9', 'ADQUISICIONES GRAVADAS DESTINADAS A OPERACIONES GRAVADAS Y/O DE EXPORTACIÓN', cabecera_style)
        ws.write(9, 10, 'BASE IMPONIBLE', cabecera_style)
        ws.write(9, 11, 'IGV', cabecera_style)
        ws.merge_range('M7:N9', 'ADQUISICIONES GRAVADAS DESTINADAS A OPERACIONES GRAVADAS Y/O DE EXPORTACIÓN Y A OPERACIONES NO GRAVADAS', cabecera_style)
        ws.write(9, 12, 'BASE IMPONIBLE', cabecera_style)
        ws.write(9, 13, 'IGV', cabecera_style)
        ws.merge_range('O7:P9', 'ADQUISICIONES GRAVADAS DESTINADAS A OPERACIONES NO GRAVADAS', cabecera_style)
        ws.write(9, 14, 'BASE IMPONIBLE', cabecera_style)
        ws.write(9, 15, 'IGV', cabecera_style)
        ws.merge_range('Q7:Q10', 'VALOR DE LAS ADQUISIONES NO GRAVADAS', cabecera_style)
        ws.merge_range('R7:R10', 'ISC', cabecera_style)
        ws.merge_range('S7:S10', 'IMPUESTO AL CONSUMO DE LAS BOLSAS DE PLÁSTICO', cabecera_style)
        ws.merge_range('T7:T10', 'OTROS TRIBUTOS Y CARGOS', cabecera_style)
        ws.merge_range('U7:U10', 'IMPORTE TOTAL', cabecera_style)
        ws.merge_range('V7:V10', 'N° DE COMPROBANTE DE PAGO  EMITIDO POR SUJETO NO DOMICILIADO', cabecera_style)
        ws.merge_range('W7:X8', 'CONSTANCIA DE DEPÓSITO DE DETRACCIÓN', cabecera_style)
        ws.merge_range('W9:W10', 'NÚMERO', cabecera_style)
        ws.merge_range('X9:X10', 'FECHA DE EMISIÓN', cabecera_style)
        ws.merge_range('Y7:Y10', 'TIPO DE CAMBIO', cabecera_style)
        ws.merge_range('Z7:AC8', 'REFERENCIA DEL COMPROBANTE DE PAGO QUE SE MODIFICA', cabecera_style)
        ws.merge_range('Z9:Z10', 'FECHA', cabecera_style)
        ws.merge_range('AA9:AA10', 'TIPO (TABLA 10)', cabecera_style)
        ws.merge_range('AB9:AB10', 'SERIE', cabecera_style)
        ws.merge_range('AC9:AC10', 'N° DEL COMPROBANTE DE PAGO O DOCUMENTO', cabecera_style)
        ws.merge_range('AD7:AD10', 'PORC IGV', cabecera_style)
        ws.merge_range('AE7:AE10', 'IMPORTE TOTAL EN DOLARES', cabecera_style)

        for num, line in enumerate(self.line_ids):
            ws.write(10 + num, 0, line.correlativo if line.correlativo else '', data_style)
            ws.write(10 + num, 1, line.fecha_emision if line.fecha_emision else '', fch_style)
            ws.write(10 + num, 2, line.fecha_vencimiento if line.fecha_vencimiento else '', fch_style)
            ws.write(10 + num, 3, line.comprobante_tipo if line.comprobante_tipo else '', data_style)
            ws.write(10 + num, 4, line.comprobante_serie if line.comprobante_serie else '', data_style)
            ws.write(10 + num, 5, line.ano_dua if line.ano_dua else '', data_style)
            ws.write(10 + num, 6, line.comprobante_correlativo if line.comprobante_correlativo else '', data_style)
            ws.write(10 + num, 7, line.cliente_tipo_doc if line.cliente_tipo_doc else '', data_style)
            ws.write(10 + num, 8, line.cliente_num_doc if line.cliente_num_doc else '', data_style)
            ws.write(10 + num, 9, line.cliente_nombre if line.cliente_nombre else '', data_style)
            ws.write(10 + num, 10, line.base_imponible if line.base_imponible else 0.00, data_style)
            ws.write(10 + num, 11, line.igv if line.igv else 0.00, data_style)
            ws.write(10 + num, 12, 0.00, data_style)
            ws.write(10 + num, 13, 0.00, data_style)
            ws.write(10 + num, 14, 0.00, data_style)
            ws.write(10 + num, 15, 0.00, data_style)
            ws.write(10 + num, 16, line.importe_no_gravado, data_style)
            ws.write(10 + num, 17, 0.00, data_style)
            ws.write(10 + num, 18, 0.00, data_style)
            ws.write(10 + num, 19, line.otro_tributo, data_style)
            ws.write(10 + num, 20, line.importe_total if line.importe_total else 0.00, data_style)
            ws.write(10 + num, 21, '', data_style)
            ws.write(10 + num, 22, line.num_det if line.num_det else '', data_style)
            ws.write(10 + num, 23, line.fch_det if line.fch_det else '', fch_style)
            ws.write(10 + num, 24, line.tipo_cambio if line.tipo_cambio else 0.00, tipo_cambio_style)
            ws.write(10 + num, 25, line.nc_fch if line.nc_fch else '', fch_style)
            ws.write(10 + num, 26, line.nc_tipo if line.nc_tipo else '', data_style)
            ws.write(10 + num, 27, line.nc_serie if line.nc_serie else '', data_style)
            ws.write(10 + num, 28, line.nc_correlativo if line.nc_correlativo else '', data_style)
            ws.write(10 + num, 29, line.por_igv, data_style)
            ws.write(10 + num, 30, line.total_dolares, data_style)

        ws.set_column('A:A', 18)
        ws.set_column('B:B', 16)
        ws.set_column('C:C', 13)
        ws.set_column('D:D', 10)
        ws.set_column('E:E', 18)
        ws.set_column('F:F', 19)
        ws.set_column('G:G', 10)
        ws.set_column('H:H', 12)
        ws.set_column('I:I', 12)
        ws.set_column('J:J', 50)
        ws.set_column('K:AE', 14)

        ws.set_row(6, 43)
        ws.set_row(7, 40)
        ws.set_row(8, 33)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            inicio = '{0}{1:02d}{2:02d}'.format(self.date_from.year, self.date_from.month, self.date_from.day)
            fin = '{0}{1:02d}{2:02d}'.format(self.date_to.year, self.date_to.month, self.date_to.day)
            filename_field = 'PLE_8_1_{0}_{1}'.format(inicio, fin)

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

    def descargar_txt(self):
        mes_ple = self.date_from.month
        fecha_limite = self.date_to + dateutil.relativedelta.relativedelta(months=1)
        txt_detalle = ""
        periodo = '{0}{1:02d}00'.format(
            self.date_from.year,
            self.date_from.month
        )
        for line in self.line_ids.filtered(lambda o: o.comprobante_tipo != '91'):
            move_name = line.move_id.name.split('/')
            if len(move_name) != 4:
                raise UserError('El nombre de la factura de proveedor {0},'
                                'no cumple con el formato estandar: '
                                'FACTU/ANO/MES/CORRELATIVO'.format(line.move_id.name))
            indicador = 'M{0}{1}{2}'.format(
                move_name[1][-2:],
                move_name[2],
                move_name[3],
            )
            fecha_emision = ''
            if line.fecha_emision:
                fecha_emision = '{0:02d}/{1:02d}/{2}'.format(
                    line.fecha_emision.day,
                    line.fecha_emision.month,
                    line.fecha_emision.year,
                )
            fch_det = ''
            if line.fch_det:
                fch_det = '{0:02d}/{1:02d}/{2}'.format(
                    line.fch_det.day,
                    line.fch_det.month,
                    line.fch_det.year,
                )

            fecha_vencimiento = line.fecha_vencimiento
            if line.fecha_vencimiento > fecha_limite:
                fecha_vencimiento = fecha_limite

            fecha_vencimiento_final = ''
            if fecha_vencimiento:
                fecha_vencimiento_final = '{0:02d}/{1:02d}/{2}'.format(
                    fecha_vencimiento.day,
                    fecha_vencimiento.month,
                    fecha_vencimiento.year,
                )

            txt_detalle += "{0}|{1}|{2}|{3}|{4}|{5}|{6}|{7}|{8}|{9}|{10}|{11}|{12}|{13}|{14}|{15}|{16}|{17}|{18}|{19}|{20}|{21}|{22}|{23}|{24}|{25}|{26}|{27}|{28}|{29}|{30}|{31}|{32}|{33}|{34}|{35}|{36}|{37}|{38}|{39}|{40}|{41}|{42}|{43}\n".format(
                periodo,  # 0
                line.correlativo.replace('/', '-'),  # 1
                indicador,  # 2
                fecha_emision,  # 3
                fecha_vencimiento_final,  # 4
                line.comprobante_tipo if line.comprobante_tipo else '',  # 5
                line.comprobante_serie if line.comprobante_serie else '',  # 6
                line.ano_dua if line.ano_dua else '0',  # 7
                line.comprobante_correlativo if line.comprobante_correlativo else '',  # 8
                '',  # 9
                line.cliente_tipo_doc if line.cliente_tipo_doc else '',  # 10
                line.cliente_num_doc if line.cliente_num_doc else '',  # 11
                line.cliente_nombre if line.cliente_nombre else '',  # 12
                '{0:.2f}'.format(self.my_round(line.base_imponible, 2)) if line.base_imponible else 0.00,  # 13
                '{0:.2f}'.format(self.my_round(line.igv, 2)) if line.igv else 0.00,  # 14
                '0.00',  # 15
                '0.00',  # 16
                '0.00',  # 17
                '0.00',  # 18
                '{0:.2f}'.format(self.my_round(line.importe_no_gravado, 2)) if line.importe_no_gravado else '0.00',  # 19
                '0.00',  # 20
                '0.00',  # 21
                '{0:.2f}'.format(self.my_round(line.otro_tributo, 2)) if line.otro_tributo else '0.00',  # 22
                '{0:.2f}'.format(self.my_round(line.importe_total, 2)) if line.importe_total else '0.00',  # 23
                'PEN',  # 24
                '{0:.3f}'.format(self.my_round(line.tipo_cambio, 3)) if line.tipo_cambio else '0.000',  # 25
                '{0:02d}/{1:02d}/{2}'.format(
                    line.nc_fch.day,
                    line.nc_fch.month,
                    line.nc_fch.year,
                ) if line.nc_fch else '01/01/0001',  # 26
                line.nc_tipo if line.nc_tipo else '',  # 27
                line.nc_serie if line.nc_serie else '',  # 28
                '',  # 29
                line.nc_correlativo if line.nc_correlativo else '',  # 30
                fch_det if fch_det else '01/01/0001',  # 31
                line.num_det if line.num_det else '',  # 32
                '1' if line.move_id.tipo_detraccion else '',  # 33
                '',  # 34
                '',  # 35
                '',  # 36
                '',  # 37
                '',  # 38
                '',  # 39
                '',  # 40
                '1' if mes_ple == line.fecha_emision.month else '6',  # 41
                '',  # 42
                '',  # 43
            )

        output = io.BytesIO(io.StringIO(txt_detalle).read().encode('utf8'))
        temporal_id = self.env['archivo.temporal'].create({
            'filecontent': base64.b64encode(output.read()),
        })
        inicio = '{0}{1:02d}{2:02d}'.format(self.date_from.year, self.date_from.month, self.date_from.day)
        fin = '{0}{1:02d}{2:02d}'.format(self.date_to.year, self.date_to.month, self.date_to.day)
        filename_field = 'PLE_8_1_{0}_{1}'.format(inicio, fin)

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
                    '&filename={1}.txt'.format(
                        temporal_id.id,
                        filename_field
                    )
                ),
            }
        else:
            raise UserError('Hubo un error en la descarga')

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)


class ReportPle81Line(models.Model):
    _name = 'report.ple.8.1.line'
    _order = 'sequence'
    _description = 'Detalle de registro de ventas e ingresos'

    ple_id = fields.Many2one(comodel_name='report.ple.8.1')
    move_id = fields.Many2one(
        comodel_name='account.move',
        string='Comprobante',
    )
    correlativo = fields.Char(string='Correlativo')
    fecha_emision = fields.Date(string='Fecha emisión')
    fecha_vencimiento = fields.Date(string='Fecha vencimiento')
    comprobante_tipo = fields.Char(string='Tipo documento')
    comprobante_serie = fields.Char(string='Núm. serie')
    comprobante_correlativo = fields.Char(string='Núm. correlativo')
    cliente_tipo_doc = fields.Char(string='Cliente tipo doc.')
    cliente_num_doc = fields.Char(string='Cliente núm. doc.')
    cliente_nombre = fields.Char(string='Cliente')
    base_imponible = fields.Float(string='Base imponible')
    igv = fields.Float(string='IGV')
    importe_total = fields.Float(string='Importe documento')
    importe_no_gravado = fields.Float(string='Importe no gravado')
    otro_tributo = fields.Float(string='Otro tributo')
    tipo_cambio = fields.Float(
        string='Tipo de cambio',
        digits=(16, 3),
    )
    nc_fch = fields.Date(string='NC Fecha')
    nc_tipo = fields.Char(string='NC Tipo')
    nc_serie = fields.Char(string='NC Serie')
    nc_correlativo = fields.Char(string='NC Correlativo')
    fch_det = fields.Date(string='Fecha detraccion')
    num_det = fields.Char(string='Num. detraccion')
    por_igv = fields.Float(string='Porcentaje IGV')
    sequence = fields.Integer(string='Secuencia')
    ano_dua = fields.Char(string='Año DUA')
    total_dolares = fields.Float(string='Total dolares')
