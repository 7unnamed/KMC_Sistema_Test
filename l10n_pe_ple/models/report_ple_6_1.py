# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class ReportPle61(models.Model):
    _name = 'report.ple.6.1'
    _description = 'FORMATO 6.1: LIBRO MAYOR'

    name = fields.Char(
        string='Nombre',
        default='/',
    )
    date_from = fields.Date(string='Fecha Desde', required=True)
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
        comodel_name='report.ple.6.1.line',
        inverse_name='ple_id',
        string='Detalle del libro',
        readonly=True,
    )

    @api.depends("date_from")
    def _compute_date(self):
        for record in self:
            if record.date_from:
                first_date = record.date_from.replace(day=1)
                last_date = first_date + dateutil.relativedelta.relativedelta(months=1, days=-1)
                record.date_to = last_date
            else:
                record.date_to = False

    def generar(self):
        move_line_ids = self.env['account.move.line'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
            ('company_id', '=', self.company_id.id),
        ])
        self.line_ids.unlink()
        lineas = []
        for move_line in move_line_ids:
            lineas.append((0, 0, {
                'move_line_id': move_line.id,
                'periodo': self.date_to.strftime('%Y%m') + "00",
                'cuo': move_line.move_id.name[:40] if move_line.move_id.name else '',
                'correlativo': move_line.move_id.ref[:10] if move_line.move_id.ref else '',
                'codigo_cuenta': move_line.account_id.code or '',
                'unidad_operacion': '',  # Si aplica, puedes definirlo aquí
                'centro_costos': '',  # Si aplica, puedes definirlo aquí
                'tipo_moneda': move_line.currency_id.name if move_line.currency_id else 'PEN',
                'tipo_documento': move_line.partner_id.l10n_latam_identification_type_id.l10n_pe_vat_code or '',
                'numero_documento': move_line.partner_id.vat or '',
                'tipo_comprobante': move_line.move_id.l10n_latam_document_type_id.code or '',
                'numero_comprobante': move_line.move_id.name or '',
                'fecha_contable': move_line.date,
                'fecha_operacion': move_line.date,
                'descripcion': move_line.name or '',
                'glosa_referencial': '',  # Si aplica, puedes definirlo aquí
                'debe': move_line.debit,
                'haber': move_line.credit,
                'dato_estructurado': '',  # Si aplica, puedes definirlo aquí
                'estado': '1',
            }))
        self.write({'line_ids': lineas})

    def generar_txt(self):
        contenido_txt = ""
        for line in self.line_ids:
            contenido_txt += (
                f"{line.periodo}|{line.cuo}|{line.correlativo}|{line.codigo_cuenta}|"
                f"{line.unidad_operacion or ''}|{line.centro_costos or ''}|"
                f"{line.tipo_moneda or 'PEN'}|{line.tipo_documento or ''}|{line.numero_documento or ''}|"
                f"{line.tipo_comprobante or ''}|{''}|{line.numero_comprobante or ''}|"  # Número de serie vacío si no aplica
                f"{line.fecha_contable.strftime('%d/%m/%Y') if line.fecha_contable else ''}|{''}|"
                f"{line.fecha_operacion.strftime('%d/%m/%Y') if line.fecha_operacion else ''}|"
                f"{line.descripcion[:200] if line.descripcion else ''}|{line.glosa_referencial or ''}|"
                f"{line.debe:.2f}|{line.haber:.2f}|"
                f"{line.dato_estructurado or ''}|{line.estado}|\n"
            )

        file_name = f"LE{self.company_id.vat}{self.date_from.strftime('%Y%m')}006010001111.txt"
        file_content = base64.b64encode(contenido_txt.encode('utf-8'))

        attachment = self.env['ir.attachment'].create({
            'name': file_name,
            'datas': file_content,
            'type': 'binary',
            'mimetype': 'text/plain',
            'res_model': self._name,
            'res_id': self.id,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }

    def descargar_excel(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Libro Mayor')

        # Formatos
        titulo_format = wb.add_format({'bold': True, 'align': 'center', 'bg_color': '#D9D9D9'})
        cabecera_format = wb.add_format({'bold': True, 'bg_color': '#394746', 'color': '#FFFFFF'})
        data_format = wb.add_format({'num_format': '#,##0.00'})

        # Títulos
        ws.write(0, 0, 'PERIODO')
        ws.write(0, 1, 'CUO')
        ws.write(0, 2, 'CORRELATIVO')
        ws.write(0, 3, 'CÓDIGO CUENTA')
        ws.write(0, 4, 'DEBE')
        ws.write(0, 5, 'HABER')
        ws.write(0, 6, 'DESCRIPCIÓN')

        # Datos
        row = 1
        for line in self.line_ids:
            ws.write(row, 0, line.periodo)
            ws.write(row, 1, line.cuo)
            ws.write(row, 2, line.correlativo)
            ws.write(row, 3, line.codigo_cuenta)
            ws.write(row, 4, line.debe, data_format)
            ws.write(row, 5, line.haber, data_format)
            ws.write(row, 6, line.descripcion)
            row += 1

        wb.close()
        output.seek(0)
        file_content = base64.b64encode(output.read())

        attachment = self.env['ir.attachment'].create({
            'name': f"LibroMayor_{self.date_from.strftime('%Y%m%d')}_{self.date_to.strftime('%Y%m%d')}.xlsx",
            'datas': file_content,
            'type': 'binary',
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'res_model': self._name,
            'res_id': self.id,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }


class ReportPle61Line(models.Model):
    _name = 'report.ple.6.1.line'
    _description = 'Detalle del Libro Mayor'

    ple_id = fields.Many2one('report.ple.6.1', string='PLE Libro Mayor')
    move_line_id = fields.Many2one('account.move.line', string='Línea Contable')
    periodo = fields.Char(string='Periodo')
    cuo = fields.Char(string='CUO')
    correlativo = fields.Char(string='Correlativo')
    codigo_cuenta = fields.Char(string='Código de Cuenta')
    unidad_operacion = fields.Char(string='Unidad de Operación')
    centro_costos = fields.Char(string='Centro de Costos')
    tipo_moneda = fields.Char(string='Tipo de Moneda')
    tipo_documento = fields.Char(string='Tipo de Documento')
    numero_documento = fields.Char(string='Número de Documento')
    tipo_comprobante = fields.Char(string='Tipo de Comprobante')
    numero_comprobante = fields.Char(string='Número de Comprobante')
    fecha_contable = fields.Date(string='Fecha Contable')
    fecha_vencimiento = fields.Date(string='Fecha de Vencimiento')
    fecha_operacion = fields.Date(string='Fecha de Operación')
    descripcion = fields.Char(string='Descripción')
    glosa_referencial = fields.Char(string='Glosa Referencial')
    debe = fields.Float(string='Debe')
    haber = fields.Float(string='Haber')
    dato_estructurado = fields.Char(string='Dato Estructurado')
    estado = fields.Char(string='Estado')
