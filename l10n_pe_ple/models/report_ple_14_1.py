# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import math
import dateutil.relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date


class ReportPle141(models.Model):
    _name = 'report.ple.14.1'
    _description = 'FORMATO 14.1: REGISTRO DE VENTAS E INGRESOS'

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
        comodel_name='report.ple.14.1.line',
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
                ('report_type', '=', '14.1'),
            ])
            if not ple_configuration_id:
                self.env['ple.configuration'].create({
                    'company_id': line.id,
                    'report_type': '14.1',
                })
            else:
                if len(ple_configuration_id) > 1:
                    raise UserError('No puede haber más de una configuración para el PLE 14.1')

    @api.model
    def create(self, vals):
        res = super(ReportPle141, self).create(vals)
        res.update({'name': self.env['ir.sequence'].next_by_code(self._name)})
        return res

    def generar(self):
        ple_configuration_id = self.env['ple.configuration'].search([
            ('company_id', '=', self.env.company.id),
            ('report_type', '=', '14.1'),
        ])
        if not ple_configuration_id:
            raise UserError('No existe configuración para el libro 14.1')

        move_ids = self.env['account.move'].search([
            ('invoice_date', '>=', self.date_from),
            ('invoice_date', '<=', self.date_to),
            ('state', 'in', ['posted', 'cancel']),
            ('journal_id', 'in', ple_configuration_id.journal_ids.ids),
            ('company_id', '=', self.company_id.id),
            # ('currency_id', '=', self.currency_id.id),
            ('move_type', 'in', ['out_invoice', 'out_refund']),
            ('name', '!=', '/'),
        ], order='date asc, name asc')
        payment_ids = self.env['account.payment'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('state', '=', 'posted'),
            ('payment_type', '=', 'inbound'),
            ('partner_type', '=', 'customer'),
        ])

        exonerado_tax_ids = self.env['account.tax'].search([
            ('l10n_pe_edi_tax_code', '=', '9997'),
            ('type_tax_use', '=', 'sale'),
        ])
        if not exonerado_tax_ids:
            raise UserError('No se encontró configurado ningún tipo de impuesto Exonerado para ventas.')

        inafecto_tax_ids = self.env['account.tax'].search([
            ('l10n_pe_edi_tax_code', 'in', ['9996', '9998']),
            ('type_tax_use', '=', 'sale'),
        ])
        if not inafecto_tax_ids:
            raise UserError('No se encontró configurado ningún tipo de impuesto Inafecto para ventas.')

        self.line_ids.unlink()
        lineas = []
        sequence = 1
        mes = '{0:02d}'.format(self.date_from.month)
        for num, move_id in enumerate(move_ids):
            es_exonerado = False
            es_inafecto = False

            payment_filtrada_ids = payment_ids.filtered(
                lambda x: move_id.id in x.reconciled_invoice_ids.ids
            )

            currency_usd_id = self.env.ref('base.USD')
            tipo_cambio = self.env['res.currency.rate'].search([
                ('currency_id', '=', currency_usd_id.id),
                ('name', '<=', move_id.invoice_date),
            ], order='name desc', limit=1).rate_pe

            base_imponible = move_id.amount_untaxed
            igv = move_id.amount_tax
            importe_total = move_id.amount_total
            if move_id.currency_id == self.env.ref('base.USD'):
                base_imponible = base_imponible * tipo_cambio
                igv = igv * tipo_cambio
                importe_total = importe_total * tipo_cambio
            if move_id.move_type == 'out_refund':
                base_imponible = (-1) * base_imponible
                igv = (-1) * igv
                importe_total = (-1) * importe_total

            impuesto_id = move_id.invoice_line_ids[:1].tax_ids[:1]
            if impuesto_id in exonerado_tax_ids:
                es_exonerado = True
            if impuesto_id in inafecto_tax_ids:
                es_inafecto = True

            data = {
                'move_id': move_id.id,
                'correlativo': 'RV{0}{1:04d}'.format(mes, num + 1),
                'fecha_emision': move_id.invoice_date,
                'fecha_vencimiento': move_id.invoice_date_due if not payment_filtrada_ids else payment_filtrada_ids[0].date,
                'comprobante_tipo': move_id.l10n_latam_document_type_id.code,
                'comprobante_serie': move_id.name.split('-')[0] if '-' in move_id.name else '',
                'comprobante_correlativo': move_id.name.split('-')[1] if '-' in move_id.name else '',
                'cliente_tipo_doc': move_id.partner_id.l10n_latam_identification_type_id.l10n_pe_vat_code if move_id.state != 'cancel' else '0',
                'cliente_num_doc': move_id.partner_id.vat if move_id.state != 'cancel' else '0',
                'cliente_nombre': move_id.partner_id.name if move_id.state != 'cancel' else 'ANULADO',
                'base_imponible': base_imponible if move_id.state != 'cancel' and not es_inafecto else 0,
                'igv': igv if move_id.state != 'cancel' else 0,
                'importe_total': importe_total if move_id.state != 'cancel' else 0,
                'importe_exonerado': importe_total if es_exonerado else 0,
                'importe_inafecto': importe_total if es_inafecto else 0,
                'tipo_cambio': tipo_cambio,
                'nc_fch': False,
                'nc_tipo': '',
                'nc_serie': '',
                'nc_correlativo': '',
                'por_igv': impuesto_id.amount if move_id.state != 'cancel' else 0,
                'sequence': sequence,
            }
            if move_id.move_type == 'out_refund':
                if move_id.reversed_entry_id:
                    data['nc_fch'] = move_id.reversed_entry_id.invoice_date
                    data['nc_tipo'] = move_id.reversed_entry_id.l10n_latam_document_type_id.code
                    data['nc_serie'] = move_id.reversed_entry_id.name.split('-')[0] if '-' in move_id.reversed_entry_id.name else ''
                    data['nc_correlativo'] = move_id.reversed_entry_id.name.split('-')[1] if '-' in move_id.reversed_entry_id.name else ''
                else:
                    if move_id.l10n_pe_edi_reversal_date:
                        data['nc_fch'] = move_id.l10n_pe_edi_reversal_date
                    if move_id.l10n_pe_edi_reversal_serie:
                        data['nc_tipo'] = '03' if 'B' in move_id.l10n_pe_edi_reversal_serie else '01'
                        data['nc_serie'] = move_id.l10n_pe_edi_reversal_serie
                    if move_id.l10n_pe_edi_reversal_number:
                        data['nc_correlativo'] = move_id.l10n_pe_edi_reversal_number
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

        ws.merge_range('A2:X2', 'FORMATO 14.1: "REGISTRO DE VENTAS E INGRESOS"', titulo_style)
        ws.write(2, 0, 'PERÍODO:', subtitulo_style)
        ws.write(2, 1, '{0} AL {1}'.format(format_date(self.env, fields.Date.to_string(self.date_from)), format_date(self.env, fields.Date.to_string(self.date_to))), subtitulo_style)
        ws.write(3, 0, 'RUC:', subtitulo_style)
        ws.write(3, 1, self.env.company.partner_id.vat, subtitulo_style)
        ws.write(4, 0, 'APELLIDOS Y NOMBRES, DENOMINACIÓN O RAZÓN SOCIAL:', subtitulo_style)
        ws.write(4, 3, self.env.company.name, subtitulo_style)

        ws.merge_range('A7:A9', 'NÚMERO CORRELATIVO DEL REGISTRO O CÓDIGO UNICO DE LA OPERACIÓN', cabecera_style)
        ws.merge_range('B7:B9', 'FECHA DE EMISIÓN DEL COMPROBANTE DE PAGO O DOCUMENTO', cabecera_style)
        ws.merge_range('C7:C9', 'FECHA DE VENCIMIENTO Y/O PAGO', cabecera_style)
        ws.merge_range('D7:F7', 'COMPROBANTE DE PAGO O DOCUMENTO', cabecera_style)
        ws.merge_range('D8:D9', 'TIPO (TABLA 10)', cabecera_style)
        ws.merge_range('E8:E9', 'NUMERO DE SERIE DE LA MAQUINA REGISTRADORA', cabecera_style)
        ws.merge_range('F8:F9', 'NUMERO', cabecera_style)
        ws.merge_range('G7:I7', 'INFORMACION DEL CLIENTE', cabecera_style)
        ws.merge_range('G8:H8', 'DOCUMENTO DE IDENTIDAD', cabecera_style)
        ws.write(8, 6, 'TIPO TABLA (2)', cabecera_style)
        ws.write(8, 7, 'NUMERO', cabecera_style)
        ws.merge_range('I8:I9', 'APELLIDOS Y NOMBRES, DENOMINACIÓN O RAZÓN SOCIAL', cabecera_style)
        ws.merge_range('J7:J9', 'VALOR FACTURADO DE LA EXPORTACION', cabecera_style)
        ws.merge_range('K7:K9', 'BASE IMPONIBLE DE LA OPERACIÓN GRAVADA', cabecera_style)
        ws.merge_range('L7:M7', 'IMPORTE TOTAL DE LA OPERACIÓN', cabecera_style)
        ws.merge_range('L8:L9', 'EXONERADA', cabecera_style)
        ws.merge_range('M8:M9', 'INAFECTA', cabecera_style)
        ws.merge_range('N7:N9', 'ISC', cabecera_style)
        ws.merge_range('O7:O9', 'IGV O IPM', cabecera_style)
        ws.merge_range('P7:P9', 'IMPUESTO AL CONSUMO DE LAS BOLSAS DE PLÁSTICO', cabecera_style)
        ws.merge_range('Q7:Q9', 'OTROS TRIBUTOS Y CARGOS QUE NO FORMAN PARTE DE LA BASE IMPONIBLE', cabecera_style)
        ws.merge_range('R7:R9', 'IMPORTE TOTAL DEL COMPROBANTE DE PAGO', cabecera_style)
        ws.merge_range('S7:S9', 'TIPO DE CAMBIO', cabecera_style)
        ws.merge_range('T7:W7', 'REFERENCIA DEL COMPROBANTE DE PAGO QUE SE MODIFICA', cabecera_style)
        ws.merge_range('T8:T9', 'FECHA', cabecera_style)
        ws.merge_range('U8:U9', 'TIPO (TABLA 10)', cabecera_style)
        ws.merge_range('V8:V9', 'SERIE', cabecera_style)
        ws.merge_range('W8:W9', 'N° DEL COMPROBANTE DE PAGO O DOCUMENTO', cabecera_style)
        ws.merge_range('X7:X9', 'PORC IGV', cabecera_style)

        for num, line in enumerate(self.line_ids):
            ws.write(9 + num, 0, line.correlativo if line.correlativo else '', data_style)
            ws.write(9 + num, 1, line.fecha_emision if line.fecha_emision else '', fch_style)
            ws.write(9 + num, 2, line.fecha_vencimiento if line.fecha_vencimiento else '', fch_style)
            ws.write(9 + num, 3, line.comprobante_tipo if line.comprobante_tipo else '', data_style)
            ws.write(9 + num, 4, line.comprobante_serie if line.comprobante_serie else '', data_style)
            ws.write(9 + num, 5, line.comprobante_correlativo if line.comprobante_correlativo else '', data_style)
            ws.write(9 + num, 6, line.cliente_tipo_doc if line.cliente_tipo_doc else '', data_style)
            ws.write(9 + num, 7, line.cliente_num_doc if line.cliente_num_doc else '', data_style)
            ws.write(9 + num, 8, line.cliente_nombre if line.cliente_nombre else '', data_style)
            ws.write(9 + num, 9, 0.00, data_style)
            ws.write(9 + num, 10, line.base_imponible if line.base_imponible else 0.00, data_style)
            ws.write(9 + num, 11, line.importe_exonerado, data_style)
            ws.write(9 + num, 12, line.importe_inafecto, data_style)
            ws.write(9 + num, 13, 0.00, data_style)
            ws.write(9 + num, 14, line.igv if line.igv else 0.00, data_style)
            ws.write(9 + num, 15, 0.00, data_style)
            ws.write(9 + num, 16, 0.00, data_style)
            ws.write(9 + num, 17, line.importe_total if line.importe_total else 0.00, data_style)
            ws.write(9 + num, 18, line.tipo_cambio if line.tipo_cambio else 0.00, tipo_cambio_style)
            ws.write(9 + num, 19, line.nc_fch if line.nc_fch else '', fch_style)
            ws.write(9 + num, 20, line.nc_tipo if line.nc_tipo else '', data_style)
            ws.write(9 + num, 21, line.nc_serie if line.nc_serie else '', data_style)
            ws.write(9 + num, 22, line.nc_correlativo if line.nc_correlativo else '', data_style)
            ws.write(9 + num, 23, line.por_igv, data_style)

        ws.set_column('A:A', 18)
        ws.set_column('B:B', 16)
        ws.set_column('C:C', 13)
        ws.set_column('D:D', 10)
        ws.set_column('E:E', 18)
        ws.set_column('F:F', 19)
        ws.set_column('G:G', 10)
        ws.set_column('H:H', 12)
        ws.set_column('I:I', 50)
        ws.set_column('J:X', 14)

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
            filename_field = 'PLE_14_1_{0}_{1}'.format(inicio, fin)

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
        txt_detalle = ""
        periodo = '{0}{1:02d}00'.format(
            self.date_from.year,
            self.date_from.month
        )
        for line in self.line_ids:
            fecha_emision = ''
            if line.fecha_emision:
                fecha_emision = '{0:02d}/{1:02d}/{2}'.format(
                    line.fecha_emision.day,
                    line.fecha_emision.month,
                    line.fecha_emision.year,
                )
            fecha_vencimiento = ''
            if line.fecha_vencimiento:
                fecha_vencimiento = '{0:02d}/{1:02d}/{2}'.format(
                    line.fecha_vencimiento.day,
                    line.fecha_vencimiento.month,
                    line.fecha_vencimiento.year,
                )

            txt_detalle += "{0}|{1}|{2}|{3}|{4}|{5}|{6}|{7}|{8}|{9}|{10}|{11}|{12}|{13}|{14}|{15}|{16}|{17}|{18}|{19}|{20}|{21}|{22}|{23}|{24}|{25}|{26}|{27}|{28}|{29}|{30}|{31}|{32}|{33}|{34}|{35}|{36}\n".format(
                periodo,  # 0
                line.correlativo,  # 1
                'M001',  # 2
                fecha_emision,  # 3
                '',  # 4
                line.comprobante_tipo if line.comprobante_tipo else '',  # 5
                line.comprobante_serie if line.comprobante_serie else '',  # 6
                line.comprobante_correlativo if line.comprobante_correlativo else '',  # 7
                '',  # 8
                line.cliente_tipo_doc if line.cliente_tipo_doc else '',  # 9
                line.cliente_num_doc if line.cliente_num_doc else '',  # 10
                line.cliente_nombre if line.cliente_nombre else '',  # 11
                '0.00',  # 12
                '{0:.2f}'.format(self.my_round(line.base_imponible, 2)) if line.base_imponible > 0 else '0.00',  # 13
                '{0:.2f}'.format(self.my_round(line.base_imponible, 2)) if line.base_imponible < 0 else '0.00',  # 14
                '{0:.2f}'.format(self.my_round(line.igv, 2)) if line.igv > 0 else '0.00',  # 15
                '{0:.2f}'.format(self.my_round(line.igv, 2)) if line.igv < 0 else '0.00',  # 16
                '{0:.2f}'.format(self.my_round(line.importe_exonerado, 2)),  # 17
                '{0:.2f}'.format(self.my_round(line.importe_inafecto, 2)),  # 18
                '0.00',  # 19
                '',  # 20
                '0.00',  # 21
                '0.00',  # 22
                '0.00',  # 23
                '{0:.2f}'.format(self.my_round(line.importe_total, 2)) if line.importe_total else '0.00',  # 24
                'PEN',  # 25
                '{0:.3f}'.format(self.my_round(line.tipo_cambio, 3)) if line.tipo_cambio else '0.00',  # 26
                '{0:02d}/{1:02d}/{2}'.format(
                    line.nc_fch.day,
                    line.nc_fch.month,
                    line.nc_fch.year,
                ) if line.nc_fch else '',  # 27
                line.nc_tipo if line.nc_tipo else '',  # 28
                line.nc_serie if line.nc_serie else '',  # 29
                line.nc_correlativo if line.nc_correlativo else '',  # 30
                '',  # 31
                '',  # 32
                '',  # 33
                '1' if line.move_id.state != 'cancel' else '2',  # 34
                '',  # 35
                '',  # 36
            )

        output = io.BytesIO(io.StringIO(txt_detalle).read().encode('utf8'))
        temporal_id = self.env['archivo.temporal'].create({
            'filecontent': base64.b64encode(output.read()),
        })
        inicio = '{0}{1:02d}{2:02d}'.format(self.date_from.year, self.date_from.month, self.date_from.day)
        fin = '{0}{1:02d}{2:02d}'.format(self.date_to.year, self.date_to.month, self.date_to.day)
        filename_field = 'PLE_14_1_{0}_{1}'.format(inicio, fin)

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


class ReportPle141Line(models.Model):
    _name = 'report.ple.14.1.line'
    _order = 'sequence'
    _description = 'Detalle de registro de ventas e ingresos'

    ple_id = fields.Many2one(comodel_name='report.ple.14.1')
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
    importe_exonerado = fields.Float(string='Importe exonerado')
    importe_inafecto = fields.Float(string='Importe inafecto')
    tipo_cambio = fields.Float(
        string='Tipo de cambio',
        digits=(16, 3),
    )
    nc_fch = fields.Date(string='NC Fecha')
    nc_tipo = fields.Char(string='NC Tipo')
    nc_serie = fields.Char(string='NC Serie')
    nc_correlativo = fields.Char(string='NC Correlativo')
    por_igv = fields.Float(string='Porcentaje IGV')
    sequence = fields.Integer(string='Secuencia')
